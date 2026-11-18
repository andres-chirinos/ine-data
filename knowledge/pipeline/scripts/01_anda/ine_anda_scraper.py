#!/usr/bin/env python3
"""Scraper y mapeador de acceso del catalogo ANDA del INE (Bolivia).

Consulta el catalogo completo de ANDA (`anda.ine.gob.bo`), extrae metadatos DDI
JSON, diccionario de variables, materiales relacionados y estado de acceso a
microdatos, y cruza los resultados con las bitacoras de descarga libre del
portal web del INE (`wp-integrate/vitacora_es/` y `wp-integrate/vitacora/`).
"""

from __future__ import annotations

import argparse
import csv
import json
import logging
import re
import time
import unicodedata
from collections import Counter
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import requests
import urllib3
from bs4 import BeautifulSoup

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

LOGGER = logging.getLogger("ine_anda_scraper")

ANDA_BASE = "https://anda.ine.gob.bo/index.php"
ANDA_CATALOG_SEARCH_URL = f"{ANDA_BASE}/api/catalog/search"
INE_PORTAL_BASE = "https://www.ine.gob.bo"
VITACORA_ES_URL = f"{INE_PORTAL_BASE}/wp-integrate/vitacora_es/"
INE_DATABASE_PAGES = (
    f"{INE_PORTAL_BASE}/index.php/censos-y-banco-de-datos/censos/bases-de-datos-encuestas-sociales/",
    f"{INE_PORTAL_BASE}/index.php/censos-y-banco-de-datos/censos/bases-de-datos-de-encuestas-agropecuarias/",
    f"{INE_PORTAL_BASE}/index.php/bases-de-datos-de-encuestas-agropecuarias/",
    f"{INE_PORTAL_BASE}/index.php/censos-y-banco-de-datos/bases-de-datos/",
)

MICRODATA_EXTENSIONS = frozenset(
    {".sav", ".zsav", ".por", ".dta", ".rds", ".rdata", ".sas7bdat"}
)
DOWNLOAD_ID_RE = re.compile(r"/catalog/\d+/download/(\d+)")
FORMAT_SIZE_RE = re.compile(r"\[([A-Za-z0-9_+.-]+)\s*,\s*([^\]]+)\]")
YEAR_RE = re.compile(r"(?<!\d)(19\d{2}|20\d{2})(?!\d)")
FACTOR_PAREN_RE = re.compile(r"\([^)]*factor\s+de\s+expansi[oó]n[^)]*\)", re.IGNORECASE)
RONDA_PAREN_RE = re.compile(r"\([^)]*ronda[^)]*\)", re.IGNORECASE)

ESTUDIOS_FIELDNAMES = [
    "id",
    "idno",
    "title",
    "repositoryid",
    "year_start",
    "year_end",
    "form_model",
    "estado_acceso",
    "accion_acceso",
    "link_da",
    "vitacora_match",
    "n_archivos_datos",
    "n_variables",
    "n_materiales",
    "url_ficha",
    "url_ddi_json",
    "url_get_microdata",
    "cobertura",
    "unidad_analisis",
    "productor",
    "resumen",
]

MATERIALES_FIELDNAMES = [
    "study_id",
    "idno",
    "study_title",
    "material_id",
    "title",
    "section",
    "format_hint",
    "size_hint",
    "download_url",
]

BITACORA_FIELDNAMES = [
    "source_url",
    "option_value",
    "nombre_base",
    "anio",
    "matched_anda_id",
    "matched_anda_idno",
]


@dataclass
class VitacoraEntry:
    """Entrada extraida de un selector de descarga libre en bitacora INE."""

    source_url: str
    option_value: str
    nombre_base: str
    anio: str
    matched_anda_id: str = ""
    matched_anda_idno: str = ""


@dataclass
class RelatedMaterial:
    """Recurso descargable asociado a un estudio de ANDA."""

    study_id: str
    idno: str
    study_title: str
    material_id: str
    title: str
    section: str
    format_hint: str
    size_hint: str
    download_url: str


@dataclass
class MicrodataProbe:
    """Resultado de verificar `/catalog/<id>/get-microdata` sin redireccion."""

    status_code: int
    redirects_to_login: bool
    login_url: str
    external_url: str
    data_not_available: bool


def clean_text(value: Any) -> str:
    """Normaliza espacios y saltos de linea en un valor textual."""
    if value is None:
        return ""
    text = str(value)
    return re.sub(r"\s+", " ", text).strip()


def strip_accents(text: str) -> str:
    """Convierte texto a minusculas ASCII sin tildes ni diacríticos."""
    normalized = unicodedata.normalize("NFKD", text)
    ascii_only = "".join(ch for ch in normalized if not unicodedata.combining(ch))
    return ascii_only.lower()


def build_session() -> requests.Session:
    """Crea una sesion HTTP reutilizable con cabeceras estandar y SSL tolerante."""
    session = requests.Session()
    session.verify = False
    session.headers.update(
        {
            "User-Agent": (
                "Mozilla/5.0 (compatible; ine-data-catalog-mapper/1.0; "
                "+https://anda.ine.gob.bo)"
            ),
            "Accept-Language": "es-BO,es;q=0.9,en;q=0.8",
        }
    )
    return session


def fetch_with_retry(
    session: requests.Session,
    url: str,
    *,
    params: dict[str, Any] | None = None,
    timeout: float = 25.0,
    allow_redirects: bool = True,
    max_attempts: int = 3,
) -> requests.Response:
    """Ejecuta GET HTTP con reintentos exponenciales ante fallos transitorios."""
    last_exc: Exception | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            response = session.get(
                url,
                params=params,
                timeout=(10.0, timeout),
                allow_redirects=allow_redirects,
            )
            if response.status_code >= 500 and attempt < max_attempts:
                LOGGER.warning(
                    "HTTP %s en %s (intento %d/%d); reintentando",
                    response.status_code,
                    url,
                    attempt,
                    max_attempts,
                )
                time.sleep(1.5 * attempt)
                continue
            return response
        except requests.RequestException as exc:
            last_exc = exc
            LOGGER.warning(
                "Error de red en %s (intento %d/%d): %s",
                url,
                attempt,
                max_attempts,
                exc,
            )
            if attempt < max_attempts:
                time.sleep(1.5 * attempt)
    assert last_exc is not None
    raise last_exc


def fetch_anda_catalog(
    session: requests.Session, timeout: float
) -> list[dict[str, Any]]:
    """Obtiene la lista completa de estudios desde la API de busqueda de ANDA."""
    resp = fetch_with_retry(
        session,
        ANDA_CATALOG_SEARCH_URL,
        params={"ps": 500},
        timeout=timeout,
    )
    resp.raise_for_status()
    payload = resp.json()
    result = payload.get("result") or {}
    rows = result.get("rows") or []
    LOGGER.info(
        "Catalogo ANDA obtenido: %d estudios (reportado total=%s)",
        len(rows),
        result.get("total"),
    )
    return rows


def _extract_producer_names(ddi: dict[str, Any], fallback: str) -> str:
    """Extrae nombres de productores desde DDI `authoring_entity` o `producers`."""
    study_desc = ddi.get("study_desc") or {}
    doc_desc = ddi.get("doc_desc") or {}
    names: list[str] = []

    for source in (
        study_desc.get("authoring_entity"),
        doc_desc.get("producers"),
    ):
        if isinstance(source, list):
            for item in source:
                if isinstance(item, dict):
                    name = clean_text(item.get("name"))
                    role = clean_text(item.get("role"))
                    label = f"{name} ({role})" if name and role else name
                    if label and label not in names:
                        names.append(label)
                elif isinstance(item, str):
                    val = clean_text(item)
                    if val and val not in names:
                        names.append(val)
        elif isinstance(source, str):
            val = clean_text(source)
            if val and val not in names:
                names.append(val)

    if names:
        return "; ".join(names)
    return clean_text(fallback)


def _extract_geog_coverage(study_info: dict[str, Any]) -> str:
    """Extrae cobertura geografica desde `study_info` con respaldo en `nation`."""
    coverage = clean_text(study_info.get("geog_coverage"))
    if coverage:
        return coverage
    nation = study_info.get("nation")
    if isinstance(nation, list):
        parts = [
            clean_text(n.get("name") if isinstance(n, dict) else n)
            for n in nation
        ]
        return "; ".join(p for p in parts if p)
    if isinstance(nation, dict):
        return clean_text(nation.get("name"))
    return clean_text(nation)


def _extract_access_policy(study_desc: dict[str, Any]) -> str:
    """Extrae resumen de politica/condiciones de acceso desde `data_access`."""
    data_access = study_desc.get("data_access") or {}
    dataset_use = data_access.get("dataset_use") or {}
    parts: list[str] = []

    conf_dec = dataset_use.get("conf_dec")
    if isinstance(conf_dec, list):
        for item in conf_dec:
            if isinstance(item, dict) and item.get("txt"):
                parts.append(clean_text(item.get("txt")))
    for key in ("conditions", "special_req", "disclaimer"):
        val = clean_text(dataset_use.get(key))
        if val:
            parts.append(val)
    return " | ".join(parts)


def parse_ddi_metadata(ddi: dict[str, Any], fallback_producer: str = "") -> dict[str, str]:
    """Extrae resumen, cobertura, unidad de analisis, productor y politica DDI."""
    study_desc = ddi.get("study_desc") or {}
    study_info = study_desc.get("study_info") or {}
    return {
        "resumen": clean_text(study_info.get("abstract"))
        or clean_text(study_info.get("notes")),
        "cobertura": _extract_geog_coverage(study_info),
        "unidad_analisis": clean_text(study_info.get("analysis_unit")),
        "productor": _extract_producer_names(ddi, fallback_producer),
        "politica_acceso": _extract_access_policy(study_desc),
    }


def parse_data_dictionary(html: str) -> tuple[int, int]:
    """Cuenta archivos de datos y suma variables en `/data-dictionary`."""
    soup = BeautifulSoup(html, "html.parser")
    rows = soup.select("table.table-data-files tr.data-file-row")
    if not rows:
        # Respaldo por si cambia la clase de fila pero persisten enlaces F1..Fn
        file_links = soup.select('table.data-dictionary a[href*="/data-dictionary/F"]')
        seen_urls: set[str] = set()
        total_vars = 0
        for link in file_links:
            href = link.get("href") or ""
            base_href = href.split("?", 1)[0]
            if base_href in seen_urls:
                continue
            seen_urls.add(base_href)
            tr = link.find_parent("tr")
            if tr:
                tds = tr.find_all("td")
                if len(tds) >= 3:
                    digits = re.sub(r"[^\d]", "", tds[-1].get_text())
                    if digits:
                        total_vars += int(digits)
        return len(seen_urls), total_vars

    total_variables = 0
    for tr in rows:
        tds = tr.find_all("td")
        if len(tds) >= 3:
            var_text = clean_text(tds[2].get_text())
            digits = re.sub(r"[^\d]", "", var_text)
            if digits:
                total_variables += int(digits)
    return len(rows), total_variables


def _parse_format_and_size(button_text: str, title_attr: str) -> tuple[str, str]:
    """Extrae formato y tamano desde texto tipo 'Descargar [PDF, 1.23 MB]'."""
    match = FORMAT_SIZE_RE.search(button_text)
    if match:
        return clean_text(match.group(1)).upper(), clean_text(match.group(2))
    if "." in title_attr:
        ext = Path(title_attr).suffix.lstrip(".").upper()
        return ext, ""
    return "", ""


def parse_related_materials(
    html: str, study_id: str, idno: str, study_title: str
) -> list[RelatedMaterial]:
    """Extrae todos los recursos `/download/<fid>` de `/related-materials`."""
    soup = BeautifulSoup(html, "html.parser")
    materials: list[RelatedMaterial] = []
    seen_ids: set[str] = set()

    def _add_anchor(anchor: Any, section: str, container: Any | None) -> None:
        href = anchor.get("href") or ""
        id_match = DOWNLOAD_ID_RE.search(href)
        if not id_match:
            return
        material_id = id_match.group(1)
        if material_id in seen_ids:
            return
        seen_ids.add(material_id)

        title = ""
        if container is not None:
            info = container.select_one(".resource-info")
            if info is not None:
                title = clean_text(info.get_text(" ", strip=True))
        if not title:
            title = clean_text(anchor.get("title")) or clean_text(
                anchor.get_text(" ", strip=True)
            )

        btn_text = clean_text(anchor.get_text(" ", strip=True))
        title_attr = clean_text(anchor.get("title"))
        format_hint, size_hint = _parse_format_and_size(btn_text, title_attr)

        materials.append(
            RelatedMaterial(
                study_id=str(study_id),
                idno=idno,
                study_title=study_title,
                material_id=material_id,
                title=title,
                section=section,
                format_hint=format_hint,
                size_hint=size_hint,
                download_url=urljoin("https://anda.ine.gob.bo", href),
            )
        )

    for fieldset in soup.find_all("fieldset"):
        legend = fieldset.find("legend")
        section = clean_text(legend.get_text(" ", strip=True)) if legend else ""
        for res in fieldset.select(".resource"):
            anchor = res.select_one("a.btn[href*='/download/']") or res.find(
                "a", href=DOWNLOAD_ID_RE
            )
            if anchor is not None:
                _add_anchor(anchor, section, res)
        for anchor in fieldset.find_all("a", href=DOWNLOAD_ID_RE):
            _add_anchor(anchor, section, anchor.find_parent(class_="resource"))

    for anchor in soup.find_all("a", href=DOWNLOAD_ID_RE):
        _add_anchor(anchor, "", anchor.find_parent(class_="resource"))

    return materials


def parse_get_microdata_response(
    status_code: int, headers: dict[str, str], body: str
) -> MicrodataProbe:
    """Interpreta cabeceras y HTML de `/catalog/<id>/get-microdata`."""
    lowered_headers = {k.lower(): v for k, v in headers.items()}
    location = lowered_headers.get("location", "")
    refresh = lowered_headers.get("refresh", "")

    login_url = ""
    for candidate in (location, refresh):
        if "auth/login" in candidate:
            if "url=" in candidate.lower():
                login_url = candidate.split("=", 1)[1].strip()
            else:
                login_url = candidate.strip()
            break

    redirects_to_login = bool(login_url) or (status_code in (301, 302, 303, 307, 308))
    data_not_available = "data access not available" in body.lower()

    external_url = ""
    if body and not redirects_to_login and not data_not_available:
        soup = BeautifulSoup(body, "html.parser")
        main = (
            soup.select_one(
                ".study-metadata, .tab-content, #content, main, .col-md-9, .body-content"
            )
            or soup.body
        )
        if main is not None:
            for anchor in main.find_all("a", href=True):
                href = clean_text(anchor["href"])
                if href.startswith("http") and "anda.ine.gob.bo" not in href:
                    external_url = href
                    break

    return MicrodataProbe(
        status_code=status_code,
        redirects_to_login=redirects_to_login,
        login_url=login_url,
        external_url=external_url,
        data_not_available=data_not_available,
    )


def extract_vitacora_year(nombre_base: str) -> str:
    """Extrae ano o rango de anos de una etiqueta de bitacora sin falsos anos de ponderacion."""
    cleaned = FACTOR_PAREN_RE.sub("", nombre_base)
    cleaned = RONDA_PAREN_RE.sub("", cleaned)
    years = YEAR_RE.findall(cleaned)
    if not years:
        return ""
    if len(years) == 1:
        return years[0]
    if years[0] == years[-1]:
        return years[0]
    return f"{years[0]}-{years[-1]}"


def parse_vitacora_options(html: str, source_url: str) -> list[VitacoraEntry]:
    """Extrae opciones del `<select id='proyecto' name='proyecto'>` de bitacoras INE."""
    soup = BeautifulSoup(html, "html.parser")
    select = soup.find("select", id="proyecto") or soup.find(
        "select", attrs={"name": "proyecto"}
    )
    if select is None:
        LOGGER.warning("No se encontro <select id='proyecto'> en %s", source_url)
        return []

    entries: list[VitacoraEntry] = []
    for option in select.find_all("option"):
        val = clean_text(option.get("value"))
        label = clean_text(option.get_text(" ", strip=True))
        if not val or not label:
            continue
        entries.append(
            VitacoraEntry(
                source_url=source_url,
                option_value=val,
                nombre_base=label,
                anio=extract_vitacora_year(label),
            )
        )
    return entries


def discover_and_fetch_vitacora(
    session: requests.Session, timeout: float
) -> list[VitacoraEntry]:
    """Descubre iframes `wp-integrate` en el INE y extrae todas sus bases libres."""
    vitacora_urls: list[str] = [VITACORA_ES_URL]
    seen_urls: set[str] = {VITACORA_ES_URL}

    for page_url in INE_DATABASE_PAGES:
        try:
            resp = fetch_with_retry(session, page_url, timeout=timeout, max_attempts=2)
            if resp.status_code != 200:
                continue
            soup = BeautifulSoup(resp.text, "html.parser")
            for iframe in soup.find_all("iframe", src=True):
                src = urljoin(page_url, clean_text(iframe["src"]))
                if "wp-integrate" in src and src not in seen_urls:
                    seen_urls.add(src)
                    vitacora_urls.append(src)
        except requests.RequestException as exc:
            LOGGER.warning("No se pudo explorar %s: %s", page_url, exc)

    entries: list[VitacoraEntry] = []
    for v_url in vitacora_urls:
        try:
            resp = fetch_with_retry(session, v_url, timeout=timeout)
            resp.raise_for_status()
            parsed = parse_vitacora_options(resp.text, v_url)
            LOGGER.info("Bitacora %s: %d bases extraidas", v_url, len(parsed))
            entries.extend(parsed)
        except requests.RequestException as exc:
            LOGGER.warning("Fallo al leer bitacora %s: %s", v_url, exc)
    return entries


def _detect_survey_family(text: str) -> str:
    """Identifica la familia canonica de encuesta para cruce bitacora <-> ANDA."""
    norm = strip_accents(text)
    norm = re.sub(r"[^a-z0-9]+", " ", norm).strip()

    if "censo" in norm:
        return ""
    if "encuesta de hogares" in norm and "integrada" not in norm:
        return "eh"
    if "demografia y salud" in norm:
        return "edsa"
    if "ninas ninos y adolescentes" in norm:
        return "enna"
    if "encuesta continua de empleo" in norm:
        return "ece"
    if "presupuestos familiares" in norm:
        return "epf"
    if "violencia contra las mujeres" in norm:
        return "epcvcm"
    if "consumo de alimentos fuera del hogar" in norm:
        return "ocafh"
    if "encuesta agropecuaria" in norm:
        return "ea"
    if "encuesta nacional agropecuaria" in norm:
        return "ena"
    if "mejoramiento de condiciones de vida" in norm:
        return "mecovi"
    if "encuesta integrada de hogares" in norm:
        return "eih"
    if "encuesta nacional de empleo" in norm:
        return "ene"
    if "continua de los hogares" in norm:
        return "ech"
    return ""


def _extract_year_span(text: str, allow_multi: bool = True) -> tuple[int, int] | None:
    """Extrae par `(anio_inicio, anio_fin)` de un titulo o identificador."""
    cleaned = FACTOR_PAREN_RE.sub("", text)
    cleaned = RONDA_PAREN_RE.sub("", cleaned)
    years = [int(y) for y in YEAR_RE.findall(cleaned)]
    if not years:
        return None
    if not allow_multi:
        return years[0], years[0]
    return min(years), max(years)


def match_vitacora_to_anda(
    vitacora_entries: list[VitacoraEntry], studies: list[dict[str, Any]]
) -> dict[str, list[VitacoraEntry]]:
    """Cruza entradas de bitacora libre INE con estudios de ANDA por familia y ano."""
    anda_index: list[tuple[dict[str, Any], str, tuple[int, int] | None, bool]] = []
    for st in studies:
        title = st.get("title") or ""
        idno = st.get("idno") or ""
        family = _detect_survey_family(title)
        if not family:
            continue
        span = _extract_year_span(title) or _extract_year_span(idno)
        is_quarterly_ece = family == "ece" and bool(
            re.search(r"-[1-4]T\d{4}\b|-T(?:I|II|III|IV)-\d{4}\b", idno, re.IGNORECASE)
        )
        anda_index.append((st, family, span, is_quarterly_ece))

    matches_by_study: dict[str, list[VitacoraEntry]] = {}
    for entry in vitacora_entries:
        v_family = _detect_survey_family(entry.nombre_base)
        v_span = _extract_year_span(entry.nombre_base)
        if not v_family or v_span is None:
            continue

        for st, a_family, a_span, is_quarterly_ece in anda_index:
            if v_family != a_family or a_span is None:
                continue
            if is_quarterly_ece:
                continue

            v_start, v_end = v_span
            a_start, a_end = a_span

            # Coincidencia exacta de ano/rango o rango de bitacora contenido/solapado
            # con una serie multianual (ej. ENDSA 1994 vs 1993-1994; ECE 2015-2017 vs 2015-2019).
            if v_start == v_end:
                matched = a_start <= v_start <= a_end
            else:
                overlap = max(v_start, a_start) <= min(v_end, a_end)
                matched = overlap and (a_start != a_end)

            if matched:
                sid = str(st["id"])
                entry.matched_anda_id = sid
                entry.matched_anda_idno = str(st.get("idno") or "")
                matches_by_study.setdefault(sid, []).append(entry)
                break

    return matches_by_study


def classify_study_access(
    study: dict[str, Any],
    vitacora_matches: list[VitacoraEntry],
    probe: MicrodataProbe,
    materials: list[RelatedMaterial],
    n_materiales: int,
) -> tuple[str, str]:
    """Clasifica un estudio en `(estado_acceso, accion_acceso)` segun reglas ANDA+INE."""
    study_id = str(study["id"])
    form_model = clean_text(study.get("form_model"))
    link_da = clean_text(study.get("link_da")) or probe.external_url
    url_ficha = f"{ANDA_BASE}/catalog/{study_id}"
    login_dest = (
        probe.login_url
        or f"{ANDA_BASE}/auth/login/?destination=catalog/{study_id}/get-microdata"
    )

    if vitacora_matches:
        refs = "; ".join(
            f"{m.source_url} -> {m.nombre_base} [{m.option_value}]"
            for m in vitacora_matches
        )
        notes = [f"Descarga libre sin cuenta en bitacora INE: {refs}"]
        if form_model == "licensed":
            notes.append(
                f"Nota: en ANDA figura con form_model='licensed' ({login_dest})"
            )
        elif form_model == "public":
            notes.append(f"Tambien disponible con cuenta gratuita ANDA: {login_dest}")
        return "libre_directo", ". ".join(notes)

    if form_model == "remote":
        low_link = link_da.lower()
        if "redatam" in low_link or "rpwebengine.exe" in low_link:
            return (
                "libre_redatam",
                f"Consulta en linea en Redatam sin cuenta: {link_da}",
            )
        if "dhsprogram.com" in low_link or "measuredhs.com" in low_link:
            return (
                "pedible_licencia",
                f"Requiere registro gratuito y solicitud de acceso en DHS Program: {link_da}",
            )
        if "ine.gob.bo" in low_link:
            return (
                "libre_directo",
                f"Descarga directa sin cuenta en portal externo del INE: {link_da}",
            )
        if link_da:
            return (
                "libre_directo",
                f"Acceso externo directo reportado en ANDA: {link_da}",
            )

    microdata_materials = [
        m
        for m in materials
        if f".{m.format_hint.lower()}" in MICRODATA_EXTENSIONS
        or Path(m.title).suffix.lower() in MICRODATA_EXTENSIONS
    ]
    if microdata_materials:
        urls = ", ".join(m.download_url for m in microdata_materials[:3])
        return (
            "libre_directo",
            f"Descarga directa en materiales relacionados de ANDA: {urls}",
        )

    if form_model == "public":
        return (
            "pedible_login_publico",
            f"Crear cuenta gratuita en ANDA y descargar microdatos en: {login_dest}",
        )

    if form_model == "licensed":
        return (
            "pedible_licencia",
            f"Crear cuenta en ANDA y enviar solicitud bajo licencia en: {login_dest}",
        )

    return (
        "pedible_solicitud_ine",
        (
            "Microdatos no disponibles en linea en ANDA (solicitud formal al INE); "
            f"metadatos DDI, diccionario y {n_materiales} material(es) relacionados "
            f"de descarga libre en {url_ficha}"
        ),
    )


def write_csv(
    path: Path, fieldnames: list[str], rows: list[dict[str, Any]]
) -> None:
    """Escribe lista de diccionarios a CSV UTF-8 con orden de columnas fijo."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key, "") for key in fieldnames})


def build_summary(
    estudios_rows: list[dict[str, Any]],
    materiales_rows: list[dict[str, Any]],
    bitacora_rows: list[dict[str, Any]],
    politicas_ddi_count: int = 0,
) -> dict[str, Any]:
    """Construye resumen estadistico JSON de cobertura, acceso y recursos."""
    by_form_model = dict(Counter(r["form_model"] for r in estudios_rows))
    by_estado_acceso = dict(Counter(r["estado_acceso"] for r in estudios_rows))
    by_repository = dict(Counter(r["repositoryid"] for r in estudios_rows))

    estudios_libres = [
        {
            "id": r["id"],
            "idno": r["idno"],
            "title": r["title"],
            "form_model": r["form_model"],
            "estado_acceso": r["estado_acceso"],
            "vitacora_match": r["vitacora_match"],
            "link_da": r["link_da"],
        }
        for r in estudios_rows
        if r["estado_acceso"].startswith("libre_")
    ]
    estudios_pedibles = [
        {
            "id": r["id"],
            "idno": r["idno"],
            "title": r["title"],
            "form_model": r["form_model"],
            "estado_acceso": r["estado_acceso"],
            "accion_acceso": r["accion_acceso"],
        }
        for r in estudios_rows
        if r["estado_acceso"].startswith("pedible_")
    ]

    matched_bitacora = sum(1 for b in bitacora_rows if b["matched_anda_id"])
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_estudios": len(estudios_rows),
        "por_form_model": by_form_model,
        "por_estado_acceso": by_estado_acceso,
        "por_repositoryid": by_repository,
        "totales": {
            "total_archivos_datos": sum(int(r["n_archivos_datos"]) for r in estudios_rows),
            "total_variables": sum(int(r["n_variables"]) for r in estudios_rows),
            "total_materiales_relacionados": len(materiales_rows),
            "total_bases_bitacora_ine": len(bitacora_rows),
            "bases_bitacora_emparejadas_anda": matched_bitacora,
            "bases_bitacora_sin_anda": len(bitacora_rows) - matched_bitacora,
            "estudios_con_politica_acceso_ddi": politicas_ddi_count,
            "estudios_libres": len(estudios_libres),
            "estudios_pedibles": len(estudios_pedibles),
        },
        "estudios_libres": estudios_libres,
        "estudios_pedibles": estudios_pedibles,
    }


def scrape_study(
    session: requests.Session,
    row: dict[str, Any],
    timeout: float,
) -> tuple[dict[str, Any], list[RelatedMaterial], MicrodataProbe, str]:
    """Recopila DDI, diccionario, materiales y estado get-microdata de un estudio."""
    study_id = str(row["id"])
    idno = clean_text(row.get("idno"))
    title = clean_text(row.get("title"))

    url_ficha = f"{ANDA_BASE}/catalog/{study_id}"
    url_ddi_json = f"{ANDA_BASE}/metadata/export/{study_id}/json"
    url_dd = f"{ANDA_BASE}/catalog/{study_id}/data-dictionary"
    url_rm = f"{ANDA_BASE}/catalog/{study_id}/related-materials"
    url_gm = f"{ANDA_BASE}/catalog/{study_id}/get-microdata"

    ddi_meta = {
        "resumen": "",
        "cobertura": "",
        "unidad_analisis": "",
        "productor": clean_text(row.get("authoring_entity")),
        "politica_acceso": "",
    }
    try:
        r_ddi = fetch_with_retry(session, url_ddi_json, timeout=timeout)
        if r_ddi.status_code == 200:
            ddi_meta = parse_ddi_metadata(
                r_ddi.json(), fallback_producer=clean_text(row.get("authoring_entity"))
            )
    except (requests.RequestException, ValueError) as exc:
        LOGGER.warning("Fallo DDI JSON estudio %s: %s", study_id, exc)

    n_archivos, n_variables = 0, 0
    try:
        r_dd = fetch_with_retry(session, url_dd, timeout=timeout)
        if r_dd.status_code == 200:
            n_archivos, n_variables = parse_data_dictionary(r_dd.text)
    except requests.RequestException as exc:
        LOGGER.warning("Fallo data-dictionary estudio %s: %s", study_id, exc)

    materials: list[RelatedMaterial] = []
    try:
        r_rm = fetch_with_retry(session, url_rm, timeout=timeout)
        if r_rm.status_code == 200:
            materials = parse_related_materials(r_rm.text, study_id, idno, title)
    except requests.RequestException as exc:
        LOGGER.warning("Fallo related-materials estudio %s: %s", study_id, exc)

    probe = MicrodataProbe(
        status_code=0,
        redirects_to_login=False,
        login_url="",
        external_url="",
        data_not_available=False,
    )
    try:
        r_gm = fetch_with_retry(
            session, url_gm, timeout=timeout, allow_redirects=False
        )
        probe = parse_get_microdata_response(
            r_gm.status_code, dict(r_gm.headers), r_gm.text
        )
    except requests.RequestException as exc:
        LOGGER.warning("Fallo get-microdata estudio %s: %s", study_id, exc)

    study_record = {
        "id": study_id,
        "idno": idno,
        "title": title,
        "repositoryid": clean_text(row.get("repositoryid")),
        "year_start": clean_text(row.get("year_start")),
        "year_end": clean_text(row.get("year_end")),
        "form_model": clean_text(row.get("form_model")),
        "link_da": clean_text(row.get("link_da")) or probe.external_url,
        "n_archivos_datos": n_archivos,
        "n_variables": n_variables,
        "n_materiales": len(materials),
        "url_ficha": url_ficha,
        "url_ddi_json": url_ddi_json,
        "url_get_microdata": url_gm,
        "cobertura": ddi_meta["cobertura"],
        "unidad_analisis": ddi_meta["unidad_analisis"],
        "productor": ddi_meta["productor"],
        "resumen": ddi_meta["resumen"],
    }
    return study_record, materials, probe, ddi_meta["politica_acceso"]


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Define y parsea argumentos de linea de comandos."""
    default_outdir = Path(__file__).resolve().parents[3] / "data" / "anda"
    parser = argparse.ArgumentParser(
        description=(
            "Extrae catalogo ANDA del INE Bolivia, materiales relacionados y "
            "cruce con bitacora libre del portal INE."
        )
    )
    parser.add_argument(
        "--outdir",
        type=Path,
        default=default_outdir,
        help=f"Directorio de salida (por defecto: {default_outdir})",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=0.15,
        help="Pausa en segundos entre estudios (por defecto: 0.15)",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=25.0,
        help="Timeout HTTP de lectura en segundos (por defecto: 25.0)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Limitar cantidad de estudios de ANDA a procesar (opcional)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Ejecuta el scraping sin escribir archivos en disco",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Muestra trazas detalladas de ejecucion",
    )
    return parser.parse_args(argv)


def run_pipeline(args: argparse.Namespace) -> dict[str, Any]:
    """Orquesta la extraccion completa de ANDA, bitacoras INE y generacion de salidas."""
    session = build_session()
    catalog_rows = fetch_anda_catalog(session, timeout=args.timeout)
    vitacora_entries = discover_and_fetch_vitacora(session, timeout=args.timeout)
    matches_by_study = match_vitacora_to_anda(vitacora_entries, catalog_rows)

    selected_rows = catalog_rows[: args.limit] if args.limit else catalog_rows
    total = len(selected_rows)

    estudios_rows: list[dict[str, Any]] = []
    materiales_rows: list[dict[str, Any]] = []
    politicas_ddi_count = 0

    for idx, row in enumerate(selected_rows, start=1):
        study_id = str(row["id"])
        LOGGER.info(
            "[%d/%d] Procesando estudio %s (%s)",
            idx,
            total,
            study_id,
            clean_text(row.get("idno")),
        )
        study_record, materials, probe, politica_acceso = scrape_study(
            session, row, timeout=args.timeout
        )
        if politica_acceso:
            politicas_ddi_count += 1
        v_matches = matches_by_study.get(study_id, [])
        estado_acceso, accion_acceso = classify_study_access(
            study=row,
            vitacora_matches=v_matches,
            probe=probe,
            materials=materials,
            n_materiales=len(materials),
        )
        study_record["estado_acceso"] = estado_acceso
        study_record["accion_acceso"] = accion_acceso
        study_record["vitacora_match"] = " | ".join(
            f"{m.nombre_base} [{m.option_value}]" for m in v_matches
        )
        estudios_rows.append(study_record)
        materiales_rows.extend(asdict(m) for m in materials)

        if args.delay > 0 and idx < total:
            time.sleep(args.delay)

    bitacora_rows = [asdict(entry) for entry in vitacora_entries]
    summary = build_summary(
        estudios_rows,
        materiales_rows,
        bitacora_rows,
        politicas_ddi_count=politicas_ddi_count,
    )

    if args.dry_run:
        LOGGER.info(
            "Dry-run completado: %d estudios, %d materiales, %d bases en bitacora",
            len(estudios_rows),
            len(materiales_rows),
            len(bitacora_rows),
        )
        return summary

    outdir: Path = args.outdir
    outdir.mkdir(parents=True, exist_ok=True)
    write_csv(outdir / "estudios.csv", ESTUDIOS_FIELDNAMES, estudios_rows)
    write_csv(
        outdir / "materiales_relacionados.csv",
        MATERIALES_FIELDNAMES,
        materiales_rows,
    )
    write_csv(
        outdir / "bitacora_microdatos_ine.csv",
        BITACORA_FIELDNAMES,
        bitacora_rows,
    )
    (outdir / "resumen_anda.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    LOGGER.info("Archivos guardados en %s", outdir)
    return summary


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada CLI."""
    args = parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )
    run_pipeline(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
