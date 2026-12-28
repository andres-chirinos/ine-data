#!/usr/bin/env python3
"""Read-only exporter transforming data/ and knowledge/ into compact JSON/CSV payloads for dashboard/public/data/.

Strictly read-only over data/ and knowledge/. Reads controlled taxonomies and crosswalks
directly from knowledge/ (Single Source of Truth), applies geographic normalization rules
from knowledge/rules/normalizacion_geografica_ine.md, performs deterministic stratified
sampling for /series/, and sanitizes public UI display strings while keeping downloadable
CSVs in dashboard/public/data/tables/*.csv untouched.
"""

from __future__ import annotations

import csv
import json
import re
import shutil
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import pyarrow.parquet as pq

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = REPO_ROOT / "data"
KNOWLEDGE_DIR = REPO_ROOT / "knowledge"
OUT_DIR = REPO_ROOT / "dashboard" / "public" / "data"

# Thematic domain grouping for UI palette (economía / social / territorial)
FAMILY_CATEGORY_MAP: dict[str, str] = {
    "precios_ipc": "economía",
    "comercio_exterior": "economía",
    "empleo_remuneraciones": "social",
    "agropecuaria_produccion": "territorial",
    "construccion_vivienda": "economía",
    "medio_ambiente_clima": "territorial",
    "turismo_servicios": "economía",
    "demografia_salud_educacion": "social",
    "transporte_comunicaciones": "territorial",
    "hidrocarburos_mineria": "economía",
    "encuestas_sociales": "social",
    "cuentas_nacionales_pib": "economía",
    "atencion_usuario": "social",
    "matrices_insumo_producto": "economía",
    "industria_manufacturera": "economía",
}

DEPT_SIGLAS: dict[str, str] = {
    "01": "CHQ",
    "02": "LPZ",
    "03": "CBB",
    "04": "ORU",
    "05": "PTS",
    "06": "TJA",
    "07": "SCZ",
    "08": "BEN",
    "09": "PND",
}

COLLECTION_LABELS: dict[str, str] = {
    "ENCUESTAS": "Encuestas",
    "REGISTROS_ESTADISTICOS": "Registros estadísticos",
    "CENSOS": "Censos",
    "INDICADORES": "Indicadores",
    "ESTADISTICAS_AGREGADAS": "Estadísticas agregadas",
    "central": "Colección central",
}

# Specific international exclusions per knowledge/rules/normalizacion_geografica_ine.md
# (intentionally avoids broad \binternacional\b so 38 valid Bolivian IPC items are preserved)
INTERNATIONAL_RE = re.compile(
    r"AM[EÉ]RICA\s+LATINA.*(?:ÍNDICE|INDICE)\s+DE\s+DESARROLLO\s+HUMANO|"
    r"TRINIDAD\s+(?:AND|Y)\s+TOBAGO|"
    r"PRECIOS\s+INTERNACIONALES|\(COMMODITIES\)|\bCOMMODITIES\b",
    re.I,
)

# Hydrological river-gauge exclusion before matching 08 Beni (4 Río Beni gauges)
CAUDAL_HYDRO_RE = re.compile(r"PROMEDIO\s+DE\s+CAUDALES", re.I)

# Technical bracket tokens -> clean Spanish editorial labels (None = omit when redundant)
BRACKET_HUMAN_MAP: dict[str, str | None] = {
    "ACTIVIDAD_GENERAL": "Actividad general",
    "Anual": "Anual",
    "Anuales 80-25": "Anual",
    "CUADRO Nº 1.1 ÍNDICE MENSUAL": "Índice mensual",
    "CUADRO Nº 1.2 VAR MENSUAL": "Variación mensual",
    "CUADRO Nº 1.3 VAR ACUMULADA": "Variación acumulada",
    "CUADRO Nº 1.4 VAR 12 MESES": "Variación a 12 meses",
    "ELALTO": None,
    "Empalme": "Empalme",
    "ExpActProdAño 92-26 Peso": "Anual en peso",
    "ExpActProdAño 92-26 Valor": "Anual en valor",
    "ExpActProdMes 92-26 Peso": "Mensual en peso",
    "ExpActProdMes 92-26 Valor": "Mensual en valor",
    "INDGRAL": "Índice general",
    "indgeneral": "Índice general",
    "INDICE - OCUP": "Índice de ocupación",
    "INDICE HB GI": "Índice general",
    "INDICE-EMPLEO-OCUPACION": "Índice de empleo",
    "IPMC_General": "General",
    "IPMC_Inst_Electrica": "Instalación eléctrica",
    "IPMC_Inst_Sanitaria": "Instalación sanitaria",
    "IPMC_Obra_Fina": "Obra fina",
    "IPMC_Obra_Gruesa": "Obra gruesa",
    "Mensual": "Mensual",
    "Mensuales 80-26": "Mensual",
    "Ponderadores": "Ponderadores",
    "REG METROPOLITANA KANATA": None,
    "Trimestral": "Trimestral",
    "Trimestrales 80-26": "Trimestral",
    "VAR A PERIODO ANTERIOR - OCUP": "Variación período anterior",
    "VAR A SIMILAR PERIODO - OCUP": "Variación similar período",
    "VAR%12MEN": "Variación a 12 meses",
    "VAR%12MES": "Variación a 12 meses",
    "VAR%ACUMULA": "Variación acumulada",
    "VAR%ACUM": "Variación acumulada",
    "VAR%MEN": "Variación mensual",
    "var%mensual": "Variación mensual",
    "VARIACION_12MESES": "Variación a 12 meses",
    "VAR_PERIODO_ANTERIOR": "Variación período anterior",
    "VAR_SIMILAR_ANTERIOR": "Variación similar período",
    "Variacion Periodo Anter": "Variación período anterior",
    "Variacion Similar Periodo Anter": "Variación similar período",
    "Variación anual": "Variación anual",
    "Variación_Anual": "Variación anual",
    "Índices": "Índices",
}

NUMERIC_CODE_PREFIX_RE = re.compile(r"^\s*\d+(?:\.\d+){1,5}\s*[\|:\-]\s*|^\s*\d{6,}\s*[\|:\-]\s*")
BRACKET_CODE_NUM_RE = re.compile(r"^\d+(?:\.\d+){1,5}$")
SNAKE_TOKEN_RE = re.compile(r"\b([A-Za-zÁÉÍÓÚÑáéíóúñ]+(?:_[A-Za-z0-9ÁÉÍÓÚÑáéíóúñ]+)+)\b")
PRESERVED_ACRONYMS = {
    "IPC", "PIB", "IGAE", "ICC", "IPMC", "IDH", "GLP", "GNV", "TIC", "IVU",
    "INE", "DGE", "EH", "GPS", "UPA", "CAEB", "EAIM", "EAIMCS",
    "CNPV", "CNA", "ENDSA", "EDSA", "EMIC", "EPCVCM", "ETIM", "MYPES", "MIP",
}
SPANISH_SHORT_STOPWORDS = {
    "A", "AL", "CON", "DE", "DEL", "E", "EL", "EN", "LA", "LAS", "LOS",
    "O", "POR", "SIN", "SU", "SUS", "U", "UN", "UNA", "Y",
}

SERIES_CAP_PER_FAMILY = 42


def read_csv_dicts(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in fieldnames})


def strip_accents(text: str) -> str:
    return "".join(
        ch for ch in unicodedata.normalize("NFD", text) if unicodedata.category(ch) != "Mn"
    )


def sentence_case_spanish(label: str) -> str:
    """Convert Title-Cased classification label into clean Spanish sentence case preserving acronyms."""
    words = label.strip().split()
    if not words:
        return ""
    out = []
    for idx, w in enumerate(words):
        clean_upper = re.sub(r"[^A-ZÁÉÍÓÚÑ]", "", w.upper())
        if clean_upper in PRESERVED_ACRONYMS:
            out.append(w.upper())
        elif idx == 0:
            out.append(w[0].upper() + w[1:].lower())
        else:
            out.append(w.lower())
    return " ".join(out)


def load_family_taxonomy(knowledge_dir: Path = KNOWLEDGE_DIR) -> dict[str, dict[str, str]]:
    """Load the 15 thematic families from knowledge/classifications/familias_tematicas.csv (SSOT)."""
    path = knowledge_dir / "classifications" / "familias_tematicas.csv"
    taxonomy: dict[str, dict[str, str]] = {}
    for row in read_csv_dicts(path):
        code = (row.get("code") or "").strip()
        if not code:
            continue
        raw_label = (row.get("label") or "").strip()
        taxonomy[code] = {
            "nombre": sentence_case_spanish(raw_label) if raw_label else code.replace("_", " ").capitalize(),
            "label_knowledge": raw_label,
            "categoria": FAMILY_CATEGORY_MAP.get(code, "economía"),
            "notes": (row.get("notes") or "").strip(),
        }
    return taxonomy


def load_access_taxonomy(knowledge_dir: Path = KNOWLEDGE_DIR) -> dict[str, tuple[str, str]]:
    """Load ANDA access states and parent groups from knowledge/classifications/estados_acceso_anda.csv."""
    path = knowledge_dir / "classifications" / "estados_acceso_anda.csv"
    rows = read_csv_dicts(path)
    roots: dict[str, str] = {}
    for row in rows:
        code = (row.get("code") or "").strip()
        parent = (row.get("parent_code") or "").strip()
        if code and not parent:
            roots[code] = "Libre" if code == "libre" else "Pedible"

    concise_map = {
        "libre_directo": "Descarga libre",
        "libre_redatam": "Consulta en línea",
        "pedible_login_publico": "Cuenta gratuita",
        "pedible_solicitud_ine": "Solicitud formal",
        "pedible_licencia": "Licencia externa",
    }

    access_meta: dict[str, tuple[str, str]] = {}
    for row in rows:
        code = (row.get("code") or "").strip()
        parent = (row.get("parent_code") or "").strip()
        if not code or not parent:
            continue
        group = roots.get(parent, "Pedible")
        raw_label = (row.get("label") or "").strip()
        public_label = concise_map.get(code, sentence_case_spanish(raw_label))
        access_meta[code] = (public_label, group)
    return access_meta


def _term_to_regex(term: str) -> str:
    """Turn a controlled geographic label into an accent-tolerant word-boundary regex."""
    norm = strip_accents(term).strip().lower()
    # Allow optional accented vowels for Spanish matching
    vowel_map = {
        "a": "[aá]",
        "e": "[eé]",
        "i": "[ií]",
        "o": "[oó]",
        "u": "[uú]",
        "n": "[nñ]",
    }
    parts = []
    for token in re.split(r"\s+", norm):
        if not token:
            continue
        escaped = "".join(vowel_map.get(ch, re.escape(ch)) for ch in token)
        parts.append(escaped)
    return r"\b" + r"\s+".join(parts) + r"\b"


def load_geographic_rules(
    knowledge_dir: Path = KNOWLEDGE_DIR,
) -> tuple[list[tuple[str, str, str, re.Pattern[str]]], re.Pattern[str]]:
    """Build geographic normalization rules strictly from knowledge/ classifications & crosswalks."""
    dept_csv = read_csv_dicts(knowledge_dir / "classifications" / "departamentos_ine.csv")
    xwalk_csv = read_csv_dicts(knowledge_dir / "crosswalks" / "ine_departamentos_a_ine_dpa.csv")

    labels_by_code = {r["code"].strip(): r for r in dept_csv if (r.get("code") or "").strip()}
    target_terms: dict[str, list[str]] = defaultdict(list)
    canonical_name: dict[str, str] = {}
    literal_multi_patterns: list[str] = []

    for row in xwalk_csv:
        src = (row.get("source_code") or "").strip()
        tgt = (row.get("target_code") or "").strip()
        card = (row.get("cardinality") or "").strip()
        meta = labels_by_code.get(src, {})
        label = (meta.get("label") or src.replace("_", " ")).strip()
        parent = (meta.get("parent_code") or "").strip()

        if tgt and card in {"1:1", "N:1"}:
            if not parent:
                canonical_name[tgt] = label
            # Add controlled label and key lexical alias (e.g. KANATA, ELALTO)
            target_terms[tgt].append(_term_to_regex(label))
            if src == "REGION_METROPOLITANA_KANATA":
                target_terms[tgt].append(r"\bkanata\b")
            elif src == "EL_ALTO":
                target_terms[tgt].append(r"\belalto\b")
        elif card == "1:0" and not tgt:
            # Derive literal multi-department patterns dynamically from CSV label
            # (stripping parenthetical lists like "(Chuquisaca, ...)")
            base_label = re.sub(r"\s*\([^)]*\)", "", label).strip()
            if base_label:
                literal_multi_patterns.append(_term_to_regex(base_label))

    dept_rules: list[tuple[str, str, str, re.Pattern[str]]] = []
    for code in sorted(canonical_name.keys()):
        dedup_terms = list(dict.fromkeys(target_terms[code]))
        pattern = re.compile("|".join(dedup_terms), re.I)
        dept_rules.append((code, canonical_name[code], DEPT_SIGLAS[code], pattern))

    dedup_multi = list(dict.fromkeys(literal_multi_patterns))
    literal_multi_re = re.compile(
        "|".join(dedup_multi) if dedup_multi else r"$^", re.I
    )
    return dept_rules, literal_multi_re


def classify_geography(
    text: str,
    dept_rules: list[tuple[str, str, str, re.Pattern[str]]],
    literal_multi_re: re.Pattern[str],
) -> tuple[str, str, str]:
    """Classify a series label per knowledge/rules/normalizacion_geografica_ine.md.

    Returns (scope, dept_code, dept_name) where scope is one of:
    'Internacional', 'Multidepartamental', 'Departamental', 'Nacional'.
    """
    if INTERNATIONAL_RE.search(text):
        return "Internacional", "", ""
    if literal_multi_re.search(text):
        return "Multidepartamental", "", ""

    is_caudal = bool(CAUDAL_HYDRO_RE.search(text))
    matched: list[tuple[str, str]] = []
    for code, name, _sigla, pattern in dept_rules:
        if code == "08" and is_caudal:
            continue
        if pattern.search(text):
            matched.append((code, name))

    if len(matched) == 1:
        return "Departamental", matched[0][0], matched[0][1]
    if len(matched) > 1:
        return "Multidepartamental", "", ""
    return "Nacional", "", ""


def humanize_snake_text(text: str) -> str:
    """Replace snake_case identifiers with clean space-separated human words."""
    def _repl(match: re.Match[str]) -> str:
        raw = match.group(1)
        words = [w for w in raw.split("_") if w]
        cleaned = []
        for w in words:
            if w.upper() in PRESERVED_ACRONYMS:
                cleaned.append(w.upper())
            elif w.isupper() and len(w) > 3:
                cleaned.append(w.capitalize())
            else:
                cleaned.append(w)
        return " ".join(cleaned)

    out = SNAKE_TOKEN_RE.sub(_repl, text)
    # Also replace standalone underscores separating words/years (e.g. "Vida_2002", "2003_ 2004", "Metodologico_Producción")
    out = re.sub(r"\s*_\s*", " — ", out)
    out = re.sub(r"\s{2,}", " ", out).strip()
    return out


def sanitize_series_title(raw_title: str) -> str:
    """Produce a clean, jargon-free Spanish editorial title for public UI display."""
    text = raw_title.strip()
    # Strip raw leading numeric INE table codes like "3010301 | " or "3.05.01.04 | "
    text = NUMERIC_CODE_PREFIX_RE.sub("", text)

    # Humanize or remove bracketed sheet/code tokens like [IPMC_General], [INDGRAL], [3.05.01.04]
    def _clean_bracket(match: re.Match[str]) -> str:
        inner = match.group(1).strip()
        if BRACKET_CODE_NUM_RE.match(inner):
            return ""
        if inner in BRACKET_HUMAN_MAP:
            mapped = BRACKET_HUMAN_MAP[inner]
            return f"({mapped})" if mapped else ""
        # Check case-insensitive lookup
        for k, v in BRACKET_HUMAN_MAP.items():
            if k.lower() == inner.lower():
                return f"({v})" if v else ""
        # Generic fallback: humanize snake_case / codes inside brackets
        cleaned = humanize_snake_text(inner)
        if re.match(r"^SOLICITUDES\b", cleaned, re.I):
            cleaned = cleaned.title()
        return f"({cleaned})" if cleaned else ""

    text = re.sub(r"\[([^\]]+)\]", _clean_bracket, text)

    # Strip any remaining raw numeric code pipe segment like "| 3010301 |"
    parts = [p.strip() for p in text.split("|")]
    clean_parts = []
    for p in parts:
        p = NUMERIC_CODE_PREFIX_RE.sub("", p).strip()
        if not p or BRACKET_CODE_NUM_RE.match(p) or re.fullmatch(r"\d{6,}", p):
            continue
        p = humanize_snake_text(p)
        # Clean stray footnote markers like "(1)" or "(2)" attached to titles while keeping readability
        p = re.sub(r"\s{2,}", " ", p).strip()
        if p:
            clean_parts.append(p)

    result = " | ".join(clean_parts) if clean_parts else humanize_snake_text(raw_title)
    # Remove duplicate adjacent parentheticals or stray spaces before punctuation
    result = re.sub(r"\s+([,:;])", r"\1", result)
    result = re.sub(r"\s{2,}", " ", result).strip()
    return result


def sanitize_anda_action(estado_acceso: str, raw_action: str, n_materiales: int) -> str:
    """Replace technical ANDA/DDI/form_model strings with clear, jargon-free Spanish editorial copy."""
    mat_txt = (
        f"{n_materiales} documento{'s' if n_materiales != 1 else ''} de referencia de acceso libre"
        if n_materiales > 0
        else "ficha descriptiva y diccionario de variables de acceso libre"
    )
    if estado_acceso == "libre_directo":
        if "comercio-exterior" in raw_action:
            return "Descarga directa y gratuita sin registro en el portal temático de comercio exterior del INE."
        if "cuenta gratuita" in raw_action.lower():
            return (
                "Descarga directa y gratuita en el portal público de microdatos del INE "
                "(también disponible mediante cuenta gratuita en el catálogo nacional)."
            )
        return "Descarga directa y gratuita sin registro en el portal público de microdatos del INE."
    if estado_acceso == "libre_redatam":
        return "Consulta y tabulación interactiva en línea sin registro mediante el portal censal del INE."
    if estado_acceso == "pedible_login_publico":
        return (
            "Acceso gratuito creando una cuenta en el catálogo nacional del INE y aceptando "
            "los términos de uso estadístico."
        )
    if estado_acceso == "pedible_solicitud_ine":
        return (
            f"Microdatos disponibles mediante solicitud formal dirigida al INE; "
            f"ficha metodológica, diccionario de variables y {mat_txt}."
        )
    if estado_acceso == "pedible_licencia":
        return (
            "Microdatos disponibles mediante registro gratuito y solicitud de autorización "
            "en el programa internacional de encuestas demográficas y de salud."
        )
    return "Consultar la ficha institucional en el portal del INE."


def sanitize_document_title(raw_title: str) -> str:
    """Humanize snake_case filenames, strip extensions, and fix accents/casing for public listings."""
    t = raw_title.strip()
    if not t:
        return "Documento sin título"
    # Strip trailing raw filename extensions (.pdf, .xlsx, .xls, .docx, .doc, .csv)
    t = re.sub(r"\.(?:pdf|xlsx?|docx?|csv)$", "", t, flags=re.I).strip()
    alpha = [c for c in t if c.isalpha()]
    is_all_caps = bool(alpha) and sum(1 for c in alpha if c.isupper()) / len(alpha) > 0.80
    if "_" in t or is_all_caps:
        # Handle patterns like "02 CUESTIONARIO_VIOLENCIA_casada" or "DISENO MUESTRAL EH 2020"
        t = re.sub(r"_+", " ", t)
        t = re.sub(r"\s{2,}", " ", t).strip()
        first_alpha_seen = False

        def _norm_piece(match: re.Match[str]) -> str:
            nonlocal first_alpha_seen
            piece = match.group(0)
            if not any(ch.isalpha() for ch in piece):
                return piece
            # Preserve ordinal document numbers like N°, Nº, Nª, Nª078
            if re.fullmatch(r"N[°ºª]\d*", piece):
                first_alpha_seen = True
                return piece
            # Preserve institutional/survey acronyms (including wrapped in parens/slashes/hyphens or followed by year e.g. EH2020)
            if piece.upper() in PRESERVED_ACRONYMS:
                first_alpha_seen = True
                return piece.upper()
            m_acro_num = re.fullmatch(r"([A-ZÁÉÍÓÚÑ]+)(\d+)", piece)
            if m_acro_num and m_acro_num.group(1) in PRESERVED_ACRONYMS:
                first_alpha_seen = True
                return piece
            if is_all_caps:
                if piece.islower():
                    if not first_alpha_seen:
                        first_alpha_seen = True
                        return piece[0].upper() + piece[1:]
                    return piece
                if not first_alpha_seen:
                    first_alpha_seen = True
                    return piece[0].upper() + piece[1:].lower()
                return piece.lower()
            # Mixed-case with underscores: normalize ALL-CAPS runs/stopwords while keeping Title/lower words intact
            if piece.isupper() and (len(piece) > 3 or piece in SPANISH_SHORT_STOPWORDS):
                if not first_alpha_seen:
                    first_alpha_seen = True
                    return piece[0].upper() + piece[1:].lower()
                return piece.lower()
            first_alpha_seen = True
            return piece

        t = re.sub(r"[A-Za-zÁÉÍÓÚÑáéíóúñ0-9°ºª]+", _norm_piece, t)
        if is_all_caps:
            for pat, repl in (
                (r"\bestado plurinacional de bolivia\b", "Estado Plurinacional de Bolivia"),
                (r"\bbolivia\b", "Bolivia"),
                (
                    r"\bministerio de trabajo, empleo y previsi[oó]n social\b",
                    "Ministerio de Trabajo, Empleo y Previsión Social",
                ),
                (r"\bgarmin etrex\b", "Garmin eTrex"),
            ):
                t = re.sub(pat, repl, t, flags=re.I)
    # Fix common unaccented words in filenames (case-insensitive: DISENO -> Diseño, diseno -> diseño)
    for pat, lower_form, title_form in (
        (r"\bdiseno\b", "diseño", "Diseño"),
        (r"\bmetodologico\b", "metodológico", "Metodológico"),
        (r"\bturistico\b", "turístico", "Turístico"),
        (r"\bestadisticas\b", "estadísticas", "Estadísticas"),
    ):
        t = re.sub(
            pat,
            lambda m, lf=lower_form, tf=title_form: lf if m.group(0).islower() else tf,
            t,
            flags=re.I,
        )
    return re.sub(r"\s{2,}", " ", t).strip()


def sanitize_sheet_label(raw_sheet: str) -> str:
    """Humanize technical workbook sheet codes for public preview tables (raw CSVs stay untouched)."""
    s = raw_sheet.strip()
    if re.fullmatch(r"MIP2014\d*", s, re.I):
        return "Matriz 2014"
    return sanitize_document_title(s)


def sanitize_bitacora_name(raw_name: str) -> str:
    """Humanize underscores in bitacora display previews while keeping raw CSV intact."""
    t = raw_name.strip()
    if "_" in t:
        t = re.sub(r"\s*_\s*", " ", t)
    return re.sub(r"\s{2,}", " ", t).strip()


def sanitize_general_text(text: str) -> str:
    """Remove stray technical jargon from any public UI text."""
    t = text.strip()
    t = re.sub(r"\bmetadatos\s+DDI\b", "ficha metodológica", t, flags=re.I)
    t = re.sub(r"\bdocumentaci[oó]n\s+(?:del\s+)?DDI\b", "documentación metodológica", t, flags=re.I)
    t = re.sub(r"\bDDI\b", "ficha técnica", t)
    t = re.sub(r"form_model\s*=\s*['\"]?licensed['\"]?", "acceso regulado", t, flags=re.I)
    return t


def _topic_key(clean_title: str, dept_name: str) -> str:
    """Extract normalized table/topic group key (stripping leading city/dept prefix)."""
    head = clean_title.split("|")[0].strip()
    # Remove leading "COBIJA:", "LA PAZ:", "CONURBACIÓN LA PAZ (1):", "BOLIVIA:", etc.
    if ":" in head:
        left, right = head.split(":", 1)
        if len(left) <= 45:
            head = right.strip()
    head = re.sub(r"\(\d+\)", "", head)
    head = re.sub(r"\b\d{4}\s*[-–]\s*\d{4}\b", "", head)
    head = strip_accents(head).lower()
    head = re.sub(r"[^a-z0-9]+", " ", head).strip()
    return head[:55] or "general"


def _shorten_topic(head: str, max_len: int = 72) -> str:
    """Produce a concise, distinguishing topic label from a table header."""
    h = head.strip()
    # Strip leading territory prefix if present (since we show territory explicitly)
    if ":" in h:
        left, right = h.split(":", 1)
        if len(left) <= 48:
            h = right.strip()
    h = re.sub(r"\(\d+\)", "", h).strip()
    h = re.sub(r"^BOLIVIA\s*[-–]?\s*", "", h, flags=re.I).strip()
    # Sentence-case ALL-CAPS table titles
    alpha = [c for c in h if c.isalpha()]
    if alpha and sum(1 for c in alpha if c.isupper()) / len(alpha) > 0.7:
        h = sentence_case_spanish(h)
    # Trim verbose boilerplate suffixes while keeping distinguishing subject nouns
    h = re.sub(r",?\s*(?:según|por)\s+(?:año\s+y\s+mes|mes|productos?|departamento|ciudad|categoría).*$", "", h, flags=re.I)
    h = re.sub(r",?\s*\d{4}\s*[-–]\s*\d{4}(?:\([a-z]\))?.*$", "", h, flags=re.I)
    # Compact repetitive statistical lead-in phrases so the subject stays intact
    abbrevs = [
        (r"^Variaci[oó]n porcentual mensual del [ií]ndice de precios\s+", "Var. mensual precios "),
        (r"^Variaci[oó]n porcentual acumulada del [ií]ndice de precios\s+", "Var. acumulada precios "),
        (r"^Variaci[oó]n porcentual a 12 meses del [ií]ndice de precios\s+", "Var. 12 meses precios "),
        (r"^Variaci[oó]n a 12 meses del [ií]ndice de volumen de\s+", "Var. 12 meses vol. "),
        (r"^Variaci[oó]n mensual del [ií]ndice de volumen de\s+", "Var. mensual vol. "),
        (r"^Variaci[oó]n interanual del [ií]ndice de volumen de\s+", "Var. interanual vol. "),
        (r"^Variaci[oó]n trimestral del [ií]ndice de volumen de\s+", "Var. trimestral vol. "),
        (r"^Variaci[oó]n a per[ií]odo anterior del [ií]ndice de valor unitario de\s+", "Var. período ant. valor unitario "),
        (r"^Variaci[oó]n a similar per[ií]odo del [ií]ndice de valor unitario de\s+", "Var. similar período valor unitario "),
        (r"^Variaci[oó]n acumulada del [ií]ndice del costo de la construcci[oó]n\s*", "Var. acumulada ICC "),
        (r"^Variaci[oó]n a 12 meses del [ií]ndice del costo de la construcci[oó]n\s*", "Var. 12 meses ICC "),
        (r"^Variaci[oó]n mensual del [ií]ndice del costo de la construcci[oó]n\s*", "Var. mensual ICC "),
        (r"^[IÍ]ndice del costo de la construcci[oó]n\s*", "ICC "),
        (r"^[IÍ]ndice de volumen de\s+", "Índice vol. "),
        (r"^[IÍ]ndice de precios al consumidor\b", "IPC"),
        (r"^[IÍ]ndice de precios de materiales de la construcci[oó]n\b", "IPMC"),
    ]
    for pat, repl in abbrevs:
        h = re.sub(pat, repl, h, flags=re.I)
    h = re.sub(r"\s{2,}", " ", h).strip(" ,;:-")
    if len(h) > max_len:
        h = h[: max_len - 1].rstrip(" ,;:-") + "…"
    return h


def _clean_segment(seg: str) -> str:
    s = seg.strip()
    alpha = [c for c in s if c.isalpha()]
    if alpha and len(s) > 6 and sum(1 for c in alpha if c.isupper()) / len(alpha) > 0.75:
        s = sentence_case_spanish(s)
    return re.sub(r"\s{2,}", " ", s).strip()


def _is_packaging_segment(seg: str) -> bool:
    s = strip_accents(seg).strip().lower()
    if re.fullmatch(r"\d+(?:[.,]\d+)?", s):
        return True
    if re.fullmatch(
        r"(?:pieza|unidad|kilo|kilogramo|libra|litro|metro|bolsa|caja|galon|mililitro|"
        r"gramo|miligramo|quintal|arroba|tonelada|docena|hoja|rollo|barra|tarro|frasco|"
        r"paquete|amarro|manojo|cuartilla|cm3|cc|mes|dia|hora|minuto|par|conjunto|onza|"
        r"entrada|juego|kwh|botella|lata|sobre|plato|vaso|taza|pasaje|consulta)\(?e?s?\)?",
        s,
    ):
        return True
    if s in {"servicio", "servicio(s)"}:
        return True
    if re.fullmatch(r"metro\(?s?\)?\s+(?:cuadrado|cubico)\(?s?\)?", s):
        return True
    return False


def _norm_label_key(lbl: str) -> str:
    """Normalize a display label by stripping accents, lowercasing, and collapsing punctuation."""
    return re.sub(r"[^a-z0-9]+", " ", strip_accents(lbl).lower()).strip()


def _clean_full_header(head: str, max_len: int = 84) -> str:
    """Clean a table header preserving distinguishing dimensions and trailing parenthetical tags."""
    h = head.strip()
    if ":" in h:
        left, right = h.split(":", 1)
        if len(left) <= 48:
            h = right.strip()
    h = re.sub(r"\(\d+\)", "", h).strip()
    h = re.sub(r"^BOLIVIA\s*[-–]?\s*", "", h, flags=re.I).strip()
    # Preserve trailing editorial parenthetical tag such as "(Mensual en peso)" / "(Mensual en valor)"
    trailing_tag = ""
    m_tag = re.search(r"\s*(\([^()]{3,36}\))\s*$", h)
    if m_tag:
        trailing_tag = m_tag.group(1)
        h = h[: m_tag.start()].strip(" ,;:-")
    alpha = [c for c in h if c.isalpha()]
    if alpha and sum(1 for c in alpha if c.isupper()) / len(alpha) > 0.7:
        h = sentence_case_spanish(h)
    h = re.sub(r"\s{2,}", " ", h).strip(" ,;:-")
    budget = max_len - (len(trailing_tag) + 1 if trailing_tag else 0)
    if len(h) > budget > 12:
        h = h[: budget - 1].rstrip(" ,;:-") + "…"
    return f"{h} {trailing_tag}".strip() if trailing_tag else h


def build_unique_display_labels(items: list[dict[str, Any]]) -> None:
    """Assign 100% unique, unambiguous, human-readable `etiqueta` per family (never blind 95-char slice)."""
    candidates: list[list[str]] = []

    for item in items:
        full = item["nombre"]
        parts = [p.strip() for p in full.split("|") if p.strip()]
        scope_prefix = item["departamento"] or item["ambito"] or "Nacional"
        topic_short = _shorten_topic(parts[0], max_len=66) if parts else ""
        topic_full = _shorten_topic(parts[0], max_len=92) if parts else ""
        header_dim = _clean_full_header(parts[0], max_len=78) if parts else ""
        raw_tails = [_clean_segment(p) for p in parts[1:]]

        # Separate meaningful indicator segments from trailing packaging/quantity segments (e.g. "| Pieza(s) | 1")
        meaningful_tails = [t for t in raw_tails if not _is_packaging_segment(t)]
        if not meaningful_tails:
            meaningful_tails = raw_tails

        # Remove segments that merely repeat the scope prefix or "Bolivia"
        scope_norm = strip_accents(scope_prefix).lower()
        filtered_tails = [
            t for t in meaningful_tails
            if strip_accents(t).lower() not in {scope_norm, "bolivia"}
        ]
        if not filtered_tails:
            filtered_tails = meaningful_tails

        period_tag = f"{item['inicio'][:4]}–{item['fin'][:4]}" if item["inicio"] and item["fin"] else ""

        def _fit(lbl: str, limit: int = 104) -> str:
            lbl = re.sub(r"\s{2,}", " ", lbl).strip()
            if len(lbl) <= limit:
                return lbl
            return lbl[: limit - 1].rstrip(" ,;:-/") + "…"

        if len(filtered_tails) >= 2:
            leaf = filtered_tails[-1]
            parent = filtered_tails[-2]
            if len(leaf) <= 18:
                core = f"{parent} — {leaf}"
            else:
                core = leaf
            l0 = f"{scope_prefix} · {core}"
            if topic_short and len(l0) < 46 and topic_short.lower() not in l0.lower():
                l0 = f"{l0} ({topic_short})"
            l1 = f"{scope_prefix} · {' / '.join(filtered_tails[-2:])} ({topic_short})" if topic_short else f"{scope_prefix} · {' / '.join(filtered_tails[-2:])}"
            l2 = f"{scope_prefix} · {' / '.join(filtered_tails)} ({header_dim or topic_full})" if (header_dim or topic_full) else f"{scope_prefix} · {' / '.join(filtered_tails)}"
        elif len(filtered_tails) == 1:
            leaf = filtered_tails[0]
            l0 = f"{scope_prefix} · {leaf} — {topic_short}" if topic_short else f"{scope_prefix} · {leaf}"
            l1 = f"{scope_prefix} · {leaf} — {header_dim or topic_full}" if (header_dim or topic_full) else l0
            l2 = f"{_fit(l1, 96)} ({period_tag})" if period_tag else l1
        else:
            l0 = f"{scope_prefix} · {topic_short or _clean_segment(full)}"
            l1 = f"{scope_prefix} · {header_dim or topic_full or _clean_segment(full)}"
            l2 = f"{_fit(l1, 96)} ({period_tag})" if period_tag else l1

        l3 = f"{_fit(l2, 102)} ({period_tag})" if period_tag and period_tag not in l2 else l2
        unit = item["unidad"]
        l4 = (
            f"{_fit(l3, 94)} · {unit}"
            if unit and unit.lower() not in l3.lower()
            else l3
        )

        candidates.append([_fit(l0, 96), _fit(l1, 108), _fit(l2, 114), _fit(l3, 120), _fit(l4, 128)])

    # Start with level 0, iteratively escalate colliding items using accent- & punctuation-normalized keys
    chosen = [c[0] for c in candidates]
    for level in range(1, 5):
        counts = Counter(_norm_label_key(lbl) for lbl in chosen)
        if all(v == 1 for v in counts.values()):
            break
        for idx, lbl in enumerate(chosen):
            if counts[_norm_label_key(lbl)] > 1:
                chosen[idx] = candidates[idx][level]

    # Guarantee 100% uniqueness under accent- & punctuation-normalized comparison
    final_seen: set[str] = set()
    for idx, lbl in enumerate(chosen):
        uniq = lbl
        n = 2
        while _norm_label_key(uniq) in final_seen:
            uniq = f"{lbl} ({n})"
            n += 1
        final_seen.add(_norm_label_key(uniq))
        items[idx]["etiqueta"] = uniq


def _is_headline(item: dict[str, Any]) -> int:
    """Higher score for headline/aggregate national indicators (índice general, total, tasa, saldo)."""
    norm = strip_accents(item["nombre"]).lower()
    score = 0
    for kw in (
        "indice general",
        "actividad general",
        "total",
        "saldo",
        "tasa de desocupacion",
        "tasa global",
        "exportaciones",
        "importaciones",
        "producto interno bruto",
        "igae",
        "variacion mensual",
        "variacion a 12 meses",
    ):
        if kw in norm:
            score += 2
    if item["observaciones"] >= 60:
        score += 2
    elif item["observaciones"] >= 20:
        score += 1
    return score


def _leaf_key(clean_title: str) -> str:
    """Extract normalized leaf indicator/product name (ignoring packaging & parenthetical notes)."""
    parts = [p.strip() for p in clean_title.split("|") if p.strip()]
    tails = [_clean_segment(p) for p in parts[1:]]
    meaningful = [t for t in tails if not _is_packaging_segment(t)]
    if not meaningful:
        meaningful = tails or parts
    leaf = re.sub(r"\([^)]*\)", "", meaningful[-1])
    return re.sub(r"[^a-z0-9]+", " ", strip_accents(leaf).lower()).strip()


def _subtopic_key(clean_title: str, dept_name: str) -> str:
    """Combine table topic with intermediate product/category group when available."""
    base = _topic_key(clean_title, dept_name)
    parts = [p.strip() for p in clean_title.split("|") if p.strip()]
    tails = [_clean_segment(p) for p in parts[1:]]
    meaningful = [t for t in tails if not _is_packaging_segment(t)]
    scope_norm = strip_accents(dept_name).lower()
    filtered = [t for t in meaningful if strip_accents(t).lower() not in {scope_norm, "bolivia"}]
    if len(filtered) >= 2:
        grp = re.sub(r"[^a-z0-9]+", " ", strip_accents(filtered[0]).lower()).strip()[:40]
        if grp:
            return f"{base}::{grp}"
    return base


def select_stratified_series(
    items: list[dict[str, Any]],
    cap: int = SERIES_CAP_PER_FAMILY,
) -> list[dict[str, Any]]:
    """Deterministic stratified selector balancing national headlines, all 9 departments, and distinct tables.

    Only considers temporal series (observaciones >= 2 with valid inicio/fin).
    """
    temporal = [
        x
        for x in items
        if x["observaciones"] >= 2 and x["inicio"] and x["fin"]
    ]
    if not temporal:
        return []
    if len(temporal) <= cap:
        return sorted(
            temporal,
            key=lambda x: (
                0 if x["ambito"] == "Nacional" else (1 if x["ambito"] == "Departamental" else 2),
                x["departamento_codigo"] or "99",
                -x["observaciones"],
                x["nombre"],
            ),
        )

    def _sort_key(x: dict[str, Any]) -> tuple[Any, ...]:
        return (-_is_headline(x), -x["observaciones"], x["inicio"], x["nombre"])

    def _dept_sort_key(x: dict[str, Any]) -> tuple[Any, ...]:
        fin_yr = int(x["fin"][:4]) if x["fin"] and x["fin"][:4].isdigit() else 0
        return (-_is_headline(x), -fin_yr, -x["observaciones"], x["nombre"])

    national = [x for x in temporal if x["ambito"] == "Nacional"]
    by_dept: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for x in temporal:
        if x["ambito"] == "Departamental" and x["departamento_codigo"]:
            by_dept[x["departamento_codigo"]].append(x)
    multi = [x for x in temporal if x["ambito"] == "Multidepartamental"]
    intl = [x for x in temporal if x["ambito"] == "Internacional"]

    def _round_robin_by_topic(
        pool: list[dict[str, Any]],
        limit: int,
        taken: set[str],
        *,
        sort_fn: Any = _sort_key,
        key_fn: Any = _topic_key,
    ) -> list[dict[str, Any]]:
        if limit <= 0 or not pool:
            return []
        topic_queues: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for item in sorted(pool, key=sort_fn):
            if item["id"] in taken:
                continue
            tk = key_fn(item["nombre"], item["departamento"])
            topic_queues[tk].append(item)
        # Order topics by best headline/obs first, then alphabetically for determinism
        ordered_topics = sorted(
            topic_queues.keys(),
            key=lambda tk: (sort_fn(topic_queues[tk][0]), tk),
        )
        picked: list[dict[str, Any]] = []
        round_idx = 0
        while len(picked) < limit:
            progressed = False
            for tk in ordered_topics:
                q = topic_queues[tk]
                if round_idx < len(q):
                    cand = q[round_idx]
                    if cand["id"] not in taken:
                        taken.add(cand["id"])
                        picked.append(cand)
                        progressed = True
                        if len(picked) >= limit:
                            break
            if not progressed:
                break
            round_idx += 1
        return picked

    selected: list[dict[str, Any]] = []
    taken: set[str] = set()
    active_depts = sorted(by_dept.keys())

    # Determine balanced slot budgets
    n_depts = len(active_depts)
    has_nat = len(national) > 0
    has_intl = len(intl) > 0
    has_multi = len(multi) > 0

    if n_depts >= 2:
        # Reserve enough slots so EVERY represented department gets balanced coverage (at least 2-3 each)
        dept_budget = min(sum(len(v) for v in by_dept.values()), max(n_depts * 2, min(27, cap - (12 if has_nat else 0))))
        if has_nat:
            nat_budget = min(len(national), max(10, cap - dept_budget - (3 if has_multi else 0) - (4 if has_intl else 0)))
        else:
            nat_budget = 0
    elif n_depts == 1:
        # e.g. cuentas_nacionales_pib / construccion_vivienda where only Chuquisaca has departmental series
        dept_budget = min(len(by_dept[active_depts[0]]), 10 if has_nat else cap)
        nat_budget = min(len(national), cap - dept_budget)
    else:
        dept_budget = 0
        # e.g. comercio_exterior: ensure Bolivian national series get the vast majority, capping intl commodities
        intl_cap = min(len(intl), 6) if has_nat else min(len(intl), cap)
        multi_cap = min(len(multi), 6) if has_nat else min(len(multi), cap)
        nat_budget = min(len(national), cap - intl_cap - multi_cap)

    # 1. Pick National headline series round-robin across distinct topics
    if nat_budget > 0:
        selected.extend(_round_robin_by_topic(national, nat_budget, taken))

    # 2. Pick Departmental series round-robin across ALL represented departments,
    #    preferring recent series, distinct product/category subtopics, and avoiding leaf repetition
    if dept_budget > 0 and active_depts:
        dept_queues: dict[str, list[dict[str, Any]]] = {}
        for dcode in active_depts:
            # Prefer one (most recent / highest priority) series per leaf product first, then remainder
            ordered_raw = _round_robin_by_topic(
                by_dept[dcode],
                len(by_dept[dcode]),
                set(),
                sort_fn=_dept_sort_key,
                key_fn=_subtopic_key,
            )
            primary_leaves: set[str] = set()
            primary_q: list[dict[str, Any]] = []
            secondary_q: list[dict[str, Any]] = []
            for cand in ordered_raw:
                lk = _leaf_key(cand["nombre"])
                if lk and lk not in primary_leaves:
                    primary_leaves.add(lk)
                    primary_q.append(cand)
                else:
                    secondary_q.append(cand)
            dept_queues[dcode] = primary_q + secondary_q

        dept_used_leaves: dict[str, set[str]] = defaultdict(set)
        dept_used_subtopics: dict[str, set[str]] = defaultdict(set)
        global_leaf_counts: Counter[str] = Counter()
        dept_picked = 0
        while dept_picked < dept_budget and len(selected) < cap:
            progressed = False
            for dcode in active_depts:
                avail = [c for c in dept_queues[dcode] if c["id"] not in taken]
                if not avail:
                    continue
                # Pick best candidate prioritizing: unseen leaf in this dept, unseen subtopic in this dept,
                # fewest repetitions of the same leaf across all departments, then queue priority order.
                best_idx, cand = min(
                    enumerate(avail),
                    key=lambda pair: (
                        1 if _leaf_key(pair[1]["nombre"]) in dept_used_leaves[dcode] else 0,
                        1 if _subtopic_key(pair[1]["nombre"], pair[1]["departamento"]) in dept_used_subtopics[dcode] else 0,
                        global_leaf_counts[_leaf_key(pair[1]["nombre"])],
                        pair[0],
                    ),
                )
                _ = best_idx
                taken.add(cand["id"])
                lk = _leaf_key(cand["nombre"])
                stk = _subtopic_key(cand["nombre"], cand["departamento"])
                if lk:
                    dept_used_leaves[dcode].add(lk)
                    global_leaf_counts[lk] += 1
                dept_used_subtopics[dcode].add(stk)
                selected.append(cand)
                dept_picked += 1
                progressed = True
                if dept_picked >= dept_budget or len(selected) >= cap:
                    break
            if not progressed:
                break

    # 3. Bounded Multi-department & International slots
    if has_multi and len(selected) < cap:
        multi_limit = min(len(multi), 6, cap - len(selected))
        selected.extend(_round_robin_by_topic(multi, multi_limit, taken))
    if has_intl and len(selected) < cap:
        intl_limit = min(len(intl), 6 if has_nat or n_depts else cap, cap - len(selected))
        selected.extend(_round_robin_by_topic(intl, intl_limit, taken))

    # 4. Fill any remaining capacity up to `cap` with remaining national then departmental round-robin
    if len(selected) < cap:
        rem = cap - len(selected)
        selected.extend(_round_robin_by_topic(national, rem, taken))
    if len(selected) < cap and active_depts:
        all_dept_rem = [x for dcode in active_depts for x in by_dept[dcode] if x["id"] not in taken]
        selected.extend(_round_robin_by_topic(all_dept_rem, cap - len(selected), taken))

    return selected[:cap]


def load_family_rows(
    slug: str,
    selected_ids: set[str],
    data_dir: Path = DATA_DIR,
) -> dict[str, list[dict[str, Any]]]:
    """Read time-series points for selected series IDs from a family CSV or Parquet file."""
    fam_dir = data_dir / "familias" / slug
    pq_path = fam_dir / "datos.parquet"
    csv_path = fam_dir / "datos.csv"
    series_points: dict[str, list[dict[str, Any]]] = defaultdict(list)

    if pq_path.is_file():
        table = pq.read_table(pq_path, columns=["serie_id", "fecha", "periodo", "valor"])
        sids = table["serie_id"].to_pylist()
        fechas = table["fecha"].to_pylist()
        periodos = table["periodo"].to_pylist()
        valores = table["valor"].to_pylist()
        for sid, fecha, periodo, val in zip(sids, fechas, periodos, valores):
            if sid not in selected_ids or val is None:
                continue
            try:
                fval = float(val)
            except (TypeError, ValueError):
                continue
            series_points[sid].append(
                {
                    "fecha": str(fecha or ""),
                    "periodo": str(periodo or ""),
                    "valor": round(fval, 4),
                }
            )
    elif csv_path.is_file():
        with csv_path.open("r", encoding="utf-8", newline="") as fh:
            for row in csv.DictReader(fh):
                sid = row.get("serie_id", "")
                if sid not in selected_ids:
                    continue
                raw_val = row.get("valor", "")
                if raw_val in ("", None):
                    continue
                try:
                    fval = float(raw_val)
                except ValueError:
                    continue
                series_points[sid].append(
                    {
                        "fecha": row.get("fecha", "") or "",
                        "periodo": row.get("periodo", "") or "",
                        "valor": round(fval, 4),
                    }
                )

    for sid, pts in series_points.items():
        pts.sort(key=lambda item: (item["fecha"], item["periodo"]))
    return dict(series_points)


def export_explorer_data(
    data_dir: Path = DATA_DIR,
    knowledge_dir: Path = KNOWLEDGE_DIR,
    out_dir: Path = OUT_DIR,
) -> dict[str, Any]:
    """Run the full read-only export from data/ + knowledge/ into out_dir."""
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    tables_dir = out_dir / "tables"
    previews_dir = out_dir / "previews"
    samples_dir = out_dir / "series_samples"
    tables_dir.mkdir(parents=True, exist_ok=True)
    previews_dir.mkdir(parents=True, exist_ok=True)
    samples_dir.mkdir(parents=True, exist_ok=True)

    # 0. Load Single Source of Truth classifications & crosswalks from knowledge/
    family_meta = load_family_taxonomy(knowledge_dir)
    access_meta = load_access_taxonomy(knowledge_dir)
    dept_rules, literal_multi_re = load_geographic_rules(knowledge_dir)

    # 1. Load ANDA studies & materials
    estudios_raw = read_csv_dicts(data_dir / "anda" / "estudios.csv")
    materiales_raw = read_csv_dicts(data_dir / "anda" / "materiales_relacionados.csv")
    bitacora_raw = read_csv_dicts(data_dir / "anda" / "bitacora_microdatos_ine.csv")

    acceso_counts: dict[str, dict[str, Any]] = {}
    coleccion_counts: Counter[str] = Counter()
    estudios_ui: list[dict[str, Any]] = []
    estudios_csv_rows: list[dict[str, Any]] = []
    total_variables = 0
    estudios_libres = 0
    estudios_pedibles = 0
    estudios_years: list[int] = []

    for row in estudios_raw:
        acc_code = (row.get("estado_acceso") or "").strip()
        acc_label, acc_group = access_meta.get(acc_code, ("Otro", "Pedible"))
        col_raw = (row.get("repositoryid") or "").strip()
        col_label = COLLECTION_LABELS.get(col_raw, col_raw or "General")
        n_vars = int(row.get("n_variables") or 0)
        n_files = int(row.get("n_archivos_datos") or 0)
        n_mats = int(row.get("n_materiales") or 0)
        y_start = int(row.get("year_start") or 0)
        y_end = int(row.get("year_end") or 0)
        if y_start > 0:
            estudios_years.append(y_start)
        if y_end > 0:
            estudios_years.append(y_end)
        total_variables += n_vars
        if acc_group == "Libre":
            estudios_libres += 1
        else:
            estudios_pedibles += 1

        bucket = acceso_counts.setdefault(
            acc_code,
            {
                "codigo": acc_code,
                "etiqueta": acc_label,
                "grupo": acc_group,
                "estudios": 0,
                "variables": 0,
                "materiales": 0,
            },
        )
        bucket["estudios"] += 1
        bucket["variables"] += n_vars
        bucket["materiales"] += n_mats
        coleccion_counts[col_label] += 1

        periodo = (
            f"{y_start}–{y_end}"
            if y_start > 0 and y_end > 0 and y_start != y_end
            else (str(y_start) if y_start > 0 else "Serie continua")
        )
        raw_title = (row.get("title") or "").strip()
        raw_resumen = (row.get("resumen") or "").strip()
        raw_action = (row.get("accion_acceso") or "").strip()

        estudios_ui.append(
            {
                "id": row.get("id", ""),
                "codigo": row.get("idno", ""),
                "titulo": sanitize_general_text(raw_title),
                "coleccion": col_label,
                "periodo": periodo,
                "anio_inicio": y_start,
                "anio_fin": y_end,
                "acceso": acc_label,
                "grupo": acc_group,
                "archivos": n_files,
                "variables": n_vars,
                "materiales": n_mats,
                "cobertura": sanitize_general_text(row.get("cobertura", "") or "Nacional"),
                "unidad": sanitize_general_text(row.get("unidad_analisis", "") or "No declarada"),
                "resumen": sanitize_general_text(raw_resumen)[:600],
                "url_ficha": row.get("url_ficha", ""),
                "accion": sanitize_anda_action(acc_code, raw_action, n_mats),
            }
        )
        estudios_csv_rows.append(
            {
                "Código": row.get("idno", ""),
                "Título": raw_title,
                "Colección": col_label,
                "Período": periodo,
                "Acceso": acc_label,
                "Grupo": acc_group,
                "Variables": n_vars,
                "Materiales": n_mats,
                "Cobertura": row.get("cobertura", "") or "Nacional",
            }
        )

    materiales_ui: list[dict[str, Any]] = []
    materiales_csv_rows: list[dict[str, Any]] = []
    for row in materiales_raw:
        raw_study = (row.get("study_title") or "").strip()
        raw_doc = (row.get("title") or "").strip()
        seccion = (row.get("section") or "").strip() or "Otros materiales"
        formato = (row.get("format_hint") or "").strip() or "Documento"
        tamano = (row.get("size_hint") or "").strip() or "—"
        url = (row.get("download_url") or "").strip()
        codigo = (row.get("idno") or "").strip()

        materiales_ui.append(
            {
                "estudio": sanitize_general_text(raw_study),
                "codigo": codigo,
                "titulo": sanitize_document_title(raw_doc),
                "seccion": seccion,
                "formato": formato,
                "tamano": tamano,
                "url": url,
            }
        )
        materiales_csv_rows.append(
            {
                "Código": codigo,
                "Estudio": raw_study,
                "Documento": raw_doc,
                "Sección": seccion,
                "Formato": formato,
                "Tamaño": tamano,
                "Enlace": url,
            }
        )

    # 2. Load consolidated series catalog & family summaries
    series_raw = read_csv_dicts(data_dir / "familias" / "catalogo_series.csv")
    resumen_familias = json.loads(
        (data_dir / "familias" / "resumen_familias_datos.json").read_text(encoding="utf-8")
    )
    resumen_map = {item["familia"]: item for item in resumen_familias.get("familias", [])}

    dept_totals: dict[str, dict[str, Any]] = {
        code: {
            "codigo": code,
            "departamento": name,
            "sigla": sigla,
            "series": 0,
            "observaciones": 0,
            "familias": Counter(),
            "familias_obs": Counter(),
        }
        for code, name, sigla, _ in dept_rules
    }
    multi_totals: dict[str, Any] = {
        "series": 0,
        "observaciones": 0,
        "familias": Counter(),
        "familias_obs": Counter(),
    }
    intl_series_count = 0
    fam_dept_counts: Counter[str] = Counter()
    fam_series_buckets: dict[str, list[dict[str, Any]]] = defaultdict(list)
    year_series_counts: Counter[int] = Counter()
    total_obs = 0
    all_fechas_ini: list[str] = []
    all_fechas_fin: list[str] = []

    for row in series_raw:
        slug = (row.get("familia") or "").strip()
        meta = family_meta.get(
            slug, {"nombre": slug.replace("_", " ").capitalize(), "categoria": "economía"}
        )
        n_obs = int(row.get("n_observaciones") or 0)
        total_obs += n_obs
        raw_serie_label = (row.get("serie") or "").strip()
        p_ini = (row.get("primera_fecha") or "").strip()
        p_fin = (row.get("ultima_fecha") or "").strip()
        if p_ini:
            all_fechas_ini.append(p_ini)
        if p_fin:
            all_fechas_fin.append(p_fin)

        scope, dcode, dept_name = classify_geography(raw_serie_label, dept_rules, literal_multi_re)
        if scope == "Departamental" and dcode:
            dept_totals[dcode]["series"] += 1
            dept_totals[dcode]["observaciones"] += n_obs
            dept_totals[dcode]["familias"][slug] += 1
            dept_totals[dcode]["familias_obs"][slug] += n_obs
            fam_dept_counts[slug] += 1
        elif scope == "Multidepartamental":
            multi_totals["series"] += 1
            multi_totals["observaciones"] += n_obs
            multi_totals["familias"][slug] += 1
            multi_totals["familias_obs"][slug] += n_obs
        elif scope == "Internacional":
            intl_series_count += 1

        if len(p_ini) >= 4 and len(p_fin) >= 4 and p_ini[:4].isdigit() and p_fin[:4].isdigit():
            y0 = max(1980, int(p_ini[:4]))
            y1 = min(2026, int(p_fin[:4]))
            if y0 <= y1:
                for yr in range(y0, y1 + 1):
                    year_series_counts[yr] += 1

        clean_title = sanitize_series_title(raw_serie_label)
        display_dept = dept_name if scope == "Departamental" else scope

        fam_series_buckets[slug].append(
            {
                "id": row.get("serie_id", ""),
                "familia_slug": slug,
                "familia": meta["nombre"],
                "nombre": clean_title,
                "nombre_raw": raw_serie_label,
                "unidad": (row.get("unidad") or "").strip() or "Según cuadro",
                "inicio": p_ini,
                "fin": p_fin,
                "observaciones": n_obs,
                "departamento": display_dept,
                "departamento_codigo": dcode,
                "ambito": scope,
            }
        )

    # 3. Build family summaries & stratified curated /series/ catalog
    familias_summary: list[dict[str, Any]] = []
    featured_series_catalog: list[dict[str, Any]] = []
    featured_series_raw_rows: list[dict[str, Any]] = []
    cross_sectional_families: list[dict[str, Any]] = []

    for slug, meta in family_meta.items():
        items = fam_series_buckets.get(slug, [])
        rm = resumen_map.get(slug, {})
        obs_count = sum(x["observaciones"] for x in items)
        fechas_ini = [x["inicio"] for x in items if x["inicio"]]
        fechas_fin = [x["fin"] for x in items if x["fin"]]
        temporal_count = sum(1 for x in items if x["observaciones"] >= 2)
        has_temporal = temporal_count > 0

        fam_entry = {
            "slug": slug,
            "nombre": meta["nombre"],
            "categoria": meta["categoria"],
            "series": len(items),
            "series_temporales": temporal_count,
            "tiene_series_temporales": has_temporal,
            "observaciones": obs_count,
            "archivos": int(rm.get("archivos_entrada") or 0),
            "hojas": int(rm.get("hojas_ok") or 0),
            "inicio": min(fechas_ini)[:4] if fechas_ini else "—",
            "fin": max(fechas_fin)[:4] if fechas_fin else "—",
            "series_departamentales": fam_dept_counts.get(slug, 0),
        }
        familias_summary.append(fam_entry)

        if not has_temporal:
            # 100% 1-observation cross-sectional families stay in /datos/, excluded from /series/
            cross_sectional_families.append(fam_entry)
            continue

        selected = select_stratified_series(items, cap=SERIES_CAP_PER_FAMILY)
        selected_ids = {x["id"] for x in selected}
        pts_map = load_family_rows(slug, selected_ids, data_dir=data_dir)

        kept_selected = []
        for item in selected:
            pts = pts_map.get(item["id"], [])
            if len(pts) >= 2:
                kept_selected.append(item)

        build_unique_display_labels(kept_selected)

        # Strip internal `nombre_raw` before serializing JSON catalog, keeping it for raw CSV download
        for item in kept_selected:
            featured_series_raw_rows.append(
                {
                    "Familia": item["familia"],
                    "Serie": item["nombre_raw"],
                    "Departamento": item["departamento"],
                    "Unidad": item["unidad"],
                    "Inicio": item["inicio"],
                    "Fin": item["fin"],
                    "Observaciones": item["observaciones"],
                }
            )
            featured_series_catalog.append(
                {
                    "id": item["id"],
                    "familia_slug": item["familia_slug"],
                    "familia": item["familia"],
                    "etiqueta": item["etiqueta"],
                    "nombre": item["nombre"],
                    "unidad": item["unidad"],
                    "inicio": item["inicio"],
                    "fin": item["fin"],
                    "observaciones": item["observaciones"],
                    "departamento": item["departamento"],
                    "departamento_codigo": item["departamento_codigo"],
                    "ambito": item["ambito"],
                }
            )

        write_json(
            samples_dir / f"{slug}.json",
            {
                "familia": meta["nombre"],
                "slug": slug,
                "series": {item["id"]: pts_map[item["id"]] for item in kept_selected},
            },
        )

    familias_summary.sort(key=lambda x: -x["observaciones"])

    # 4. Territory payload (9 departments + multidepartamental category + per-family obs)
    territorio_deptos = []
    for code, name, sigla, _ in dept_rules:
        d = dept_totals[code]
        por_familia = {
            slug: int(d["familias"].get(slug, 0))
            for slug in family_meta
            if d["familias"].get(slug, 0) > 0
        }
        por_familia_obs = {
            slug: int(d["familias_obs"].get(slug, 0))
            for slug in family_meta
            if d["familias_obs"].get(slug, 0) > 0
        }
        territorio_deptos.append(
            {
                "codigo": code,
                "departamento": name,
                "sigla": sigla,
                "series": d["series"],
                "observaciones": d["observaciones"],
                "familias_activas": len(por_familia),
                "por_familia": por_familia,
                "por_familia_obs": por_familia_obs,
            }
        )

    multi_por_familia = {
        slug: int(multi_totals["familias"].get(slug, 0))
        for slug in family_meta
        if multi_totals["familias"].get(slug, 0) > 0
    }
    multi_por_familia_obs = {
        slug: int(multi_totals["familias_obs"].get(slug, 0))
        for slug in family_meta
        if multi_totals["familias_obs"].get(slug, 0) > 0
    }
    territorio_multidepartamental = {
        "etiqueta": "Multidepartamental",
        "series": multi_totals["series"],
        "observaciones": multi_totals["observaciones"],
        "familias_activas": len(multi_por_familia),
        "por_familia": multi_por_familia,
        "por_familia_obs": multi_por_familia_obs,
        "nota": (
            "Agrupa series que cubren simultáneamente dos o más departamentos "
            "(Eje Central, Resto de departamentos, Beni y Pando, y Varios Departamentos). "
            "Se excluyen del mapa de nueve departamentos para evitar duplicación o atribución arbitraria. "
            "Las series de la Región Metropolitana Kanata se contabilizan en Cochabamba."
        ),
    }

    familias_territoriales = [
        {"slug": f["slug"], "nombre": f["nombre"], "series": f["series_departamentales"]}
        for f in familias_summary
        if f["series_departamentales"] > 0
    ]
    familias_territoriales.sort(key=lambda x: -x["series"])

    # 5. Write raw downloadable CSVs (tables/*.csv) AND sanitized UI previews (previews/*.json)
    familias_resumen_rows = [
        {
            "Familia": f["nombre"],
            "Categoría": f["categoria"].capitalize(),
            "Series": f["series"],
            "Observaciones": f["observaciones"],
            "Cuadros": f["archivos"],
            "Inicio": f["inicio"],
            "Fin": f["fin"],
            "Series departamentales": f["series_departamentales"],
        }
        for f in familias_summary
    ]
    write_csv(
        tables_dir / "familias_resumen.csv",
        ["Familia", "Categoría", "Series", "Observaciones", "Cuadros", "Inicio", "Fin", "Series departamentales"],
        familias_resumen_rows,
    )
    write_json(previews_dir / "familias_resumen.json", familias_resumen_rows)

    write_csv(
        tables_dir / "estudios_anda.csv",
        ["Código", "Título", "Colección", "Período", "Acceso", "Grupo", "Variables", "Materiales", "Cobertura"],
        estudios_csv_rows,
    )
    write_json(
        previews_dir / "estudios_anda.json",
        [
            {
                "Código": e["codigo"],
                "Título": e["titulo"],
                "Colección": e["coleccion"],
                "Período": e["periodo"],
                "Acceso": e["acceso"],
                "Grupo": e["grupo"],
                "Variables": e["variables"],
                "Materiales": e["materiales"],
                "Cobertura": e["cobertura"],
            }
            for e in estudios_ui
        ],
    )

    write_csv(
        tables_dir / "materiales_anda.csv",
        ["Código", "Estudio", "Documento", "Sección", "Formato", "Tamaño", "Enlace"],
        materiales_csv_rows,
    )
    write_json(
        previews_dir / "materiales_anda.json",
        [
            {
                "Código": m["codigo"],
                "Estudio": m["estudio"],
                "Documento": m["titulo"],
                "Sección": m["seccion"],
                "Formato": m["formato"],
                "Tamaño": m["tamano"],
                "Enlace": m["url"],
            }
            for m in materiales_ui
        ],
    )

    bitacora_csv_rows = [
        {
            "Base": r.get("nombre_base", ""),
            "Año": r.get("anio", ""),
            "Código asociado": r.get("matched_anda_idno", "") or "Sin vínculo directo",
            "Enlace": r.get("source_url", ""),
        }
        for r in bitacora_raw
    ]
    write_csv(
        tables_dir / "bitacora_descargas.csv",
        ["Base", "Año", "Código asociado", "Enlace"],
        bitacora_csv_rows,
    )
    write_json(
        previews_dir / "bitacora_descargas.json",
        [
            {
                "Base": sanitize_bitacora_name(r.get("nombre_base", "")),
                "Año": r.get("anio", ""),
                "Código asociado": r.get("matched_anda_idno", "") or "Sin vínculo directo",
                "Enlace": r.get("source_url", ""),
            }
            for r in bitacora_raw
        ],
    )

    write_csv(
        tables_dir / "series_destacadas.csv",
        ["Familia", "Serie", "Departamento", "Unidad", "Inicio", "Fin", "Observaciones"],
        featured_series_raw_rows,
    )
    write_json(
        previews_dir / "series_destacadas.json",
        [
            {
                "Familia": s["familia"],
                "Serie": s["nombre"],
                "Departamento": s["departamento"],
                "Unidad": s["unidad"],
                "Inicio": s["inicio"],
                "Fin": s["fin"],
                "Observaciones": s["observaciones"],
            }
            for s in featured_series_catalog
        ],
    )

    cobertura_rows = [
        {
            "Departamento": d["departamento"],
            "Sigla": d["sigla"],
            "Series": d["series"],
            "Observaciones": d["observaciones"],
            "Familias activas": d["familias_activas"],
        }
        for d in territorio_deptos
    ]
    write_csv(
        tables_dir / "cobertura_departamental.csv",
        ["Departamento", "Sigla", "Series", "Observaciones", "Familias activas"],
        cobertura_rows,
    )
    write_json(previews_dir / "cobertura_departamental.json", cobertura_rows)

    # Export cross-sectional 1-observation families so they are directly browsable & downloadable in /datos/
    cross_sectional_datasets: list[dict[str, Any]] = []
    for fam in cross_sectional_families:
        cslug = fam["slug"]
        src_csv = data_dir / "familias" / cslug / "datos.csv"
        raw_rows = read_csv_dicts(src_csv)
        csv_export = [
            {
                "Serie": r.get("serie", ""),
                "Fecha": r.get("fecha", ""),
                "Período": r.get("periodo", ""),
                "Valor": r.get("valor", ""),
                "Unidad": r.get("unidad", "") or "Según cuadro",
                "Cuadro": r.get("hoja", ""),
            }
            for r in raw_rows
        ]
        write_csv(
            tables_dir / f"{cslug}.csv",
            ["Serie", "Fecha", "Período", "Valor", "Unidad", "Cuadro"],
            csv_export,
        )
        preview_export = [
            {
                "Serie": sanitize_series_title(r.get("serie", "")),
                "Fecha": r.get("fecha", ""),
                "Período": r.get("periodo", ""),
                "Valor": r.get("valor", ""),
                "Unidad": r.get("unidad", "") or "Según cuadro",
                "Cuadro": sanitize_sheet_label(r.get("hoja", "")),
            }
            for r in raw_rows
        ]
        write_json(previews_dir / f"{cslug}.json", preview_export)
        cross_sectional_datasets.append(
            {
                "id": cslug,
                "titulo": fam["nombre"],
                "categoria": "series",
                "descripcion": (
                    f"Registros transversales (1 observación por indicador) de {fam['nombre'].lower()} "
                    f"con {len(raw_rows):,} filas ({fam['inicio']}–{fam['fin']})."
                ).replace(",", "."),
                "filas": len(raw_rows),
                "archivo": f"tables/{cslug}.csv",
                "preview": f"previews/{cslug}.json",
                "columnas_principales": ["Serie", "Fecha", "Valor", "Unidad"],
                "column_types": {
                    "Serie": "text",
                    "Fecha": "text",
                    "Período": "text",
                    "Valor": "decimal",
                    "Unidad": "text",
                    "Cuadro": "text",
                },
                "year_columns": [],
            }
        )

    n_temporal_fams = sum(1 for f in familias_summary if f["tiene_series_temporales"])
    datasets_index = [
        {
            "id": "familias_resumen",
            "titulo": "Resumen de familias estadísticas",
            "categoria": "series",
            "descripcion": (
                f"Cobertura consolidada de las {len(familias_summary)} familias temáticas con "
                f"cantidad de series, observaciones, cuadros y años cubiertos."
            ),
            "filas": len(familias_summary),
            "archivo": "tables/familias_resumen.csv",
            "preview": "previews/familias_resumen.json",
            "columnas_principales": ["Familia", "Categoría", "Series", "Observaciones", "Cuadros", "Inicio", "Fin"],
            "column_types": {
                "Familia": "text",
                "Categoría": "text",
                "Series": "integer",
                "Observaciones": "integer",
                "Cuadros": "integer",
                "Inicio": "year",
                "Fin": "year",
                "Series departamentales": "integer",
            },
            "year_columns": ["Inicio", "Fin"],
        },
        {
            "id": "series_destacadas",
            "titulo": "Catálogo de series destacadas",
            "categoria": "series",
            "descripcion": (
                f"Selección estratificada de {len(featured_series_catalog)} series temporales representativas "
                f"de las {n_temporal_fams} familias históricas con desagregación territorial y unidades."
            ),
            "filas": len(featured_series_catalog),
            "archivo": "tables/series_destacadas.csv",
            "preview": "previews/series_destacadas.json",
            "columnas_principales": ["Familia", "Serie", "Departamento", "Inicio", "Fin", "Observaciones"],
            "column_types": {
                "Familia": "text",
                "Serie": "text",
                "Departamento": "text",
                "Unidad": "text",
                "Inicio": "text",
                "Fin": "text",
                "Observaciones": "integer",
            },
            "year_columns": [],
        },
        *cross_sectional_datasets,
        {
            "id": "cobertura_departamental",
            "titulo": "Cobertura por departamento",
            "categoria": "territorio",
            "descripcion": "Distribución de series estadísticas y observaciones en los nueve departamentos de Bolivia.",
            "filas": len(territorio_deptos),
            "archivo": "tables/cobertura_departamental.csv",
            "preview": "previews/cobertura_departamental.json",
            "columnas_principales": ["Departamento", "Sigla", "Series", "Observaciones", "Familias activas"],
            "column_types": {
                "Departamento": "text",
                "Sigla": "text",
                "Series": "integer",
                "Observaciones": "integer",
                "Familias activas": "integer",
            },
            "year_columns": [],
        },
        {
            "id": "estudios_anda",
            "titulo": "Estudios de microdatos del archivo nacional",
            "categoria": "catalogo",
            "descripcion": (
                f"Inventario completo de {len(estudios_ui)} censos, encuestas y registros estadísticos "
                f"con modalidad de acceso y conteo de variables."
            ),
            "filas": len(estudios_ui),
            "archivo": "tables/estudios_anda.csv",
            "preview": "previews/estudios_anda.json",
            "columnas_principales": ["Código", "Título", "Colección", "Período", "Acceso", "Variables"],
            "column_types": {
                "Código": "text",
                "Título": "text",
                "Colección": "text",
                "Período": "text",
                "Acceso": "text",
                "Grupo": "text",
                "Variables": "integer",
                "Materiales": "integer",
                "Cobertura": "text",
            },
            "year_columns": [],
        },
        {
            "id": "materiales_anda",
            "titulo": "Cuestionarios y documentación técnica",
            "categoria": "catalogo",
            "descripcion": (
                f"{len(materiales_ui)} cuestionarios, metodologías y reportes públicos "
                f"asociados a los estudios estadísticos."
            ),
            "filas": len(materiales_ui),
            "archivo": "tables/materiales_anda.csv",
            "preview": "previews/materiales_anda.json",
            "columnas_principales": ["Estudio", "Documento", "Sección", "Formato", "Tamaño"],
            "column_types": {
                "Código": "text",
                "Estudio": "text",
                "Documento": "text",
                "Sección": "text",
                "Formato": "text",
                "Tamaño": "text",
                "Enlace": "url",
            },
            "year_columns": [],
        },
        {
            "id": "bitacora_descargas",
            "titulo": "Bases de descarga libre",
            "categoria": "catalogo",
            "descripcion": (
                f"Listado de {len(bitacora_raw)} bases de encuestas publicadas para descarga directa "
                f"en el portal institucional."
            ),
            "filas": len(bitacora_raw),
            "archivo": "tables/bitacora_descargas.csv",
            "preview": "previews/bitacora_descargas.json",
            "columnas_principales": ["Base", "Año", "Código asociado"],
            "column_types": {
                "Base": "text",
                "Año": "year",
                "Código asociado": "text",
                "Enlace": "url",
            },
            "year_columns": ["Año"],
        },
    ]

    # 6. Global search index (jargon-free)
    search_items: list[dict[str, str]] = []
    for f in familias_summary:
        href = f"series/?familia={f['slug']}" if f["tiene_series_temporales"] else f"datos/?tabla={f['slug']}"
        search_items.append(
            {
                "tipo": "Familia",
                "titulo": f["nombre"],
                "subtitulo": (
                    f"{f['series']:,} series · {f['observaciones']:,} observaciones ({f['inicio']}–{f['fin']})"
                ).replace(",", "."),
                "href": href,
            }
        )
    for d in territorio_deptos:
        search_items.append(
            {
                "tipo": "Departamento",
                "titulo": d["departamento"],
                "subtitulo": f"{d['series']:,} series en {d['familias_activas']} familias temáticas".replace(",", "."),
                "href": f"territorio/?depto={d['codigo']}",
            }
        )
    for e in estudios_ui:
        search_items.append(
            {
                "tipo": "Estudio",
                "titulo": e["titulo"],
                "subtitulo": f"{e['coleccion']} · {e['periodo']} · {e['acceso']}",
                "href": f"catalogo/?q={e['codigo']}",
            }
        )
    for ds in datasets_index:
        search_items.append(
            {
                "tipo": "Tabla",
                "titulo": ds["titulo"],
                "subtitulo": f"{ds['filas']:,} registros · {ds['descripcion']}".replace(",", "."),
                "href": f"datos/?tabla={ds['id']}",
            }
        )

    fecha_min = min(all_fechas_ini) if all_fechas_ini else "1980-01-01"
    fecha_max = max(all_fechas_fin) if all_fechas_fin else "2026-10-01"
    anio_min = int(fecha_min[:4])
    anio_max = int(fecha_max[:4])

    timeline = [
        {"anio": yr, "series": year_series_counts[yr]}
        for yr in range(anio_min, anio_max + 1)
        if year_series_counts[yr] > 0
    ]

    summary_payload = {
        "kpis": {
            "total_series": len(series_raw),
            "total_observaciones": total_obs,
            "total_familias": len(familias_summary),
            "familias_temporales": n_temporal_fams,
            "familias_transversales": len(cross_sectional_families),
            "total_cuadros": sum(f["archivos"] for f in familias_summary),
            "total_hojas": sum(f["hojas"] for f in familias_summary),
            "total_estudios": len(estudios_ui),
            "estudios_libres": estudios_libres,
            "estudios_pedibles": estudios_pedibles,
            "estudios_anio_min": min(estudios_years) if estudios_years else 1976,
            "estudios_anio_max": max(estudios_years) if estudios_years else 2025,
            "total_materiales": len(materiales_ui),
            "total_variables": total_variables,
            "series_departamentales": sum(d["series"] for d in territorio_deptos),
            "series_multidepartamentales": multi_totals["series"],
            "series_internacionales": intl_series_count,
            "departamentos": len(territorio_deptos),
            "fecha_min": fecha_min,
            "fecha_max": fecha_max,
            "anio_min": anio_min,
            "anio_max": anio_max,
        },
        "familias": familias_summary,
        "familias_transversales": [
            {"slug": f["slug"], "nombre": f["nombre"], "series": f["series"]}
            for f in cross_sectional_families
        ],
        "acceso": sorted(acceso_counts.values(), key=lambda x: -x["estudios"]),
        "colecciones": [
            {"coleccion": k, "estudios": v} for k, v in coleccion_counts.most_common()
        ],
        "timeline": timeline,
    }

    territorio_payload = {
        "departamentos": territorio_deptos,
        "multidepartamental": territorio_multidepartamental,
        "familias": familias_territoriales,
    }

    write_json(out_dir / "summary.json", summary_payload)
    write_json(out_dir / "territorio.json", territorio_payload)
    write_json(out_dir / "series_catalog.json", featured_series_catalog)
    write_json(out_dir / "catalogo_anda.json", estudios_ui)
    write_json(out_dir / "materiales_anda.json", materiales_ui)
    write_json(out_dir / "datasets_index.json", datasets_index)
    write_json(out_dir / "search_index.json", search_items)

    print(
        f"Exported explorer data to {out_dir}: "
        f"{len(familias_summary)} families ({n_temporal_fams} temporal, {len(cross_sectional_families)} cross-sectional), "
        f"{len(featured_series_catalog)} featured series, "
        f"{len(estudios_ui)} studies, {len(materiales_ui)} materials, "
        f"{summary_payload['kpis']['total_cuadros']} cuadros, "
        f"{summary_payload['kpis']['series_departamentales']} dept / "
        f"{multi_totals['series']} multi-dept / {intl_series_count} intl series."
    )
    return summary_payload


def main() -> None:
    export_explorer_data()


if __name__ == "__main__":
    main()
