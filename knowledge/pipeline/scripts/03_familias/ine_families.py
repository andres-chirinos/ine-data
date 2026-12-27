from __future__ import annotations

import argparse
import calendar
import csv
import json
import os
import re
import shutil
import sys
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any

_UNPIVOTR_SRC = Path(
    os.environ.get("UNPIVOTR_SRC", "/home/andreschirinos/Proyectos/unpivotr-clone/src")
)
if _UNPIVOTR_SRC.exists():
    sys.path.insert(0, str(_UNPIVOTR_SRC))

try:
    from unpivotr.coercers import SPANISH_MONTHS, parse_date
except ImportError:
    from datetime import date as _date, datetime as _datetime

    SPANISH_MONTHS: dict[str, int] = {
        "ENERO": 1,
        "ENE": 1,
        "FEBRERO": 2,
        "FEB": 2,
        "MARZO": 3,
        "MAR": 3,
        "ABRIL": 4,
        "ABR": 4,
        "MAYO": 5,
        "MAY": 5,
        "JUNIO": 6,
        "JUN": 6,
        "JULIO": 7,
        "JUL": 7,
        "AGOSTO": 8,
        "AGO": 8,
        "SEPTIEMBRE": 9,
        "SEP": 9,
        "SEPT": 9,
        "SETIEMBRE": 9,
        "SET": 9,
        "OCTUBRE": 10,
        "OCT": 10,
        "NOVIEMBRE": 11,
        "NOV": 11,
        "DICIEMBRE": 12,
        "DIC": 12,
    }

    def parse_date(value: Any, default_year: int | None = None) -> str | None:
        if value is None:
            return None
        if isinstance(value, _datetime):
            return value.date().isoformat()
        if isinstance(value, _date):
            return value.isoformat()
        text = str(value).strip()
        if not text:
            return None
        m = re.match(r"^(19\d{2}|20\d{2})-(\d{2})-(\d{2})(?:[T\s].*)?$", text)
        if m:
            y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
            try:
                return _date(y, mo, d).isoformat()
            except ValueError:
                return None
        m = re.match(r"^(\d{1,2})[/-](\d{1,2})[/-](19\d{2}|20\d{2})$", text)
        if m:
            d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
            try:
                return _date(y, mo, d).isoformat()
            except ValueError:
                return None
        return None

EXTENSIONES_DATOS = {".xlsx", ".xlsm", ".xlsb", ".xls", ".ods", ".csv", ".tsv"}
PATRON_FORMULARIO = re.compile(
    r"(?:^|/|_|-|\b)(?:formulario|formato[-_\s]+informe|solicitud|plantilla)(?:\b|[-_\s]|$)",
    re.IGNORECASE,
)
PATRON_DICCIONARIO = re.compile(
    r"\bdiccionario\s+(?:bd|base\s+de\s+datos)\b",
    re.IGNORECASE,
)
YEAR_RE = re.compile(r"(?<!\d)(19\d{2}|20\d{2})(?!\d)")

# Reglas ordenadas de clasificación temática del INE: (familia, patrones en texto normalizado)
FAMILY_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "matrices_insumo_producto",
        (
            "insumo-producto",
            "insumo producto",
            "formacion-bruta-de-capital",
            "fbkf",
            "/matrices/",
        ),
    ),
    (
        "cuentas_nacionales_pib",
        (
            "pib-y-cuentas-nacionales",
            "cuentas-economicas",
            "cuentas-consolidadas",
            "producto-interno-bruto",
            "oferta-final",
            "oferta-total",
            "igae",
            "actividad-economica-igae",
        ),
    ),
    (
        "comercio_exterior",
        (
            "comercio-exterior",
            "comercio exterior",
            "exportaciones",
            "importaciones",
            "saldo-comercial",
            "terminos de intercambio",
            "precios-internacionales",
            "cuode",
        ),
    ),
    (
        "precios_ipc",
        (
            "cuadros-estadisticos-ipm",
            "cuadros-estadisticos-ipp",
            "ciudades-y-conurbaciones",
            "preciospromedio",
            "precios promedio",
            "indgral",
            "indgeneral",
            "precios al consumidor",
            "precios al por mayor",
            "precios productor",
            "nal-20",
            "ciu-20",
            "ipm-20",
            "ipp-20",
        ),
    ),
    (
        "empleo_remuneraciones",
        (
            "empleo-mercado-laboral",
            "condicion de actividad",
            "condicion-de-actividad",
            "indicadores de empleo",
            "indicadores-de-empleo",
            "grupo ocupacional",
            "desocupacion",
            "salario minimo",
            "salario-minimo",
            "salario medio",
            "salarios-renumeraciones",
            "indice de empleo",
            "enna-",
        ),
    ),
    (
        "agropecuaria_produccion",
        ("agropecuaria", "agricultura", "ganaderia", "avicultura"),
    ),
    (
        "industria_manufacturera",
        (
            "industria-manufacturera",
            "industria manufacturera",
            "estadisticas-coyunturales",
            "estadisticas-estructurales",
            "consumo intermedio",
            "mypes",
        ),
    ),
    (
        "hidrocarburos_mineria",
        (
            "hidrocarburos-mineria",
            "hidrocarburo",
            "mineria",
            "gas natural",
            "petroleo",
            "cuadros-estadisticos-h",
            "cuadros-estadisticos-m",
            "cuadros-estadisticos-s",
        ),
    ),
    (
        "turismo_servicios",
        ("turismo", "viajeros", "visitantes", "hoteleras"),
    ),
    (
        "transporte_comunicaciones",
        (
            "transportes",
            "transporte",
            "telecomunicaciones",
            "infraestructura-vial",
            "longitud-de-caminos",
            "longitud ferroviaria",
            "parque-automotor",
            "parque automotor",
            "cuadros-estadisticos-t",
            "cuadros-estadisticos-tel",
        ),
    ),
    (
        "construccion_vivienda",
        (
            "construccion",
            "contruccion",
            "cemento",
            "materiales-de-contruccion",
            "permisos-de-construccion",
            "costos-de-contruccion",
            "ipmc",
        ),
    ),
    (
        "medio_ambiente_clima",
        (
            "medio-ambiente",
            "clima-y-atmosfera",
            "temperatura media",
            "recursos-forestales",
            "recursos-hidricos",
            "registros-ambientales",
            "residuos-solidos",
            "eventos-adversos",
        ),
    ),
    (
        "demografia_salud_educacion",
        (
            "censos-y-proyecciones",
            "proyecciones de poblacion",
            "educacion-regular",
            "encuesta-de-hogares-educacion",
            "demografia-y-salud",
            "encuestas-de-hogares-salud",
            "registros-administrativos-salud",
            "seguridad-social",
            "registros-administrativos-sociales",
            "partidas de nacimiento",
        ),
    ),
    (
        "encuestas_sociales",
        (
            "encuesta-de-hogares",
            "encuestas-de-hogares",
            "encuesta-violencia",
            "estadisticas-derivadas",
            "desarrollo humano",
            "participacion-politica",
            "registros-administrativos-seguridad",
            "estadisticas-sociales",
        ),
    ),
    (
        "atencion_usuario",
        ("atencion-al-usuario", "informacion-estadistica", "reporte atenciones"),
    ),
)

EXACT_SLUG_FAMILIES: dict[str, str] = {
    "ciudades": "precios_ipc",
    "ciudades-2": "precios_ipc",
    "nacional": "precios_ipc",
    "nacional-2": "precios_ipc",
    "nacional-3": "precios_ipc",
}


def _norm(text: str) -> str:
    """Normaliza texto a minúsculas ASCII sin tildes preservando separadores."""
    decomposed = unicodedata.normalize("NFKD", text or "")
    stripped = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", stripped).strip().lower()


def _extract_date_from_text(text: str) -> str:
    """Extrae fecha ISO (YYYY-MM-DD) de un fragmento de texto o URL si existe."""
    if not text:
        return ""
    upper = text.upper()

    # Patrones tipo YYYY_MM o YYYY-MM (ej. Ciu-2026_10_1, IPM-2026_10_1, IPP-2026_09_1)
    ym = re.search(r"(?<!\d)(19\d{2}|20\d{2})[_-](0[1-9]|1[0-2])(?:[_-]\d{1,2})?(?!\d)", upper)
    if ym:
        y, m = int(ym.group(1)), int(ym.group(2))
        last_day = calendar.monthrange(y, m)[1]
        return f"{y:04d}-{m:02d}-{last_day:02d}"

    # Rango de meses + año (ej. ENERO-DICIEMBRE 2023-2024 -> fin del último mes)
    mr = re.search(
        r"\b([A-Z]{3,10})\s*[-–]\s*([A-Z]{3,10})\b",
        upper,
    )
    if mr and mr.group(2) in SPANISH_MONTHS:
        years = YEAR_RE.findall(upper)
        if years:
            y = max(int(yr) for yr in years)
            m = SPANISH_MONTHS[mr.group(2)]
            last_day = calendar.monthrange(y, m)[1]
            return f"{y:04d}-{m:02d}-{last_day:02d}"

    # Mes en español + año
    for clave, mes in SPANISH_MONTHS.items():
        if re.search(rf"\b{clave}\b", upper):
            years = YEAR_RE.findall(upper)
            if years:
                y = max(int(yr) for yr in years)
                last_day = calendar.monthrange(y, mes)[1]
                return f"{y:04d}-{mes:02d}-{last_day:02d}"

    # Rango o año único: prioriza el año más reciente de referencia
    years = YEAR_RE.findall(upper)
    if years:
        return f"{max(int(y) for y in years):04d}-01-01"
    return ""


def parse_publication(
    relpath: str,
    filename: str,
    downloaded_at: str = "",
    url: str = "",
    link_text: str = "",
) -> str:
    """Obtiene la fecha de publicación o periodo de referencia más específico disponible."""
    for candidate in (filename, url, link_text, relpath):
        found = _extract_date_from_text(candidate)
        if found:
            return found
    return parse_date(downloaded_at) or ""


def classify(
    relpath: str,
    filename: str,
    page_slug: str = "",
    source_page: str = "",
    link_text: str = "",
    status: str = "descargado",
) -> dict[str, Any]:
    """Clasifica un archivo del manifiesto INE en su familia temática y decide si procesarlo."""
    p = relpath.replace("\\", "/")
    ext = Path(filename).suffix.lower()
    slug_norm = _norm(page_slug)
    combined = " | ".join(
        _norm(part) for part in (page_slug, p, filename, source_page, link_text) if part
    )

    if status and status != "descargado":
        return {
            "familia": "",
            "procesar": False,
            "es_formulario": False,
            "motivo": f"estado descarga {status}",
        }

    if PATRON_FORMULARIO.search(p) or PATRON_FORMULARIO.search(filename) or slug_norm == "procedimientos-administrativos":
        return {
            "familia": "",
            "procesar": False,
            "es_formulario": True,
            "motivo": "formulario o plantilla",
        }

    familia = EXACT_SLUG_FAMILIES.get(slug_norm, "")
    if not familia:
        for candidate_family, patterns in FAMILY_RULES:
            if any(pat in combined for pat in patterns):
                familia = candidate_family
                break

    if not familia and ("estadisticas-economicas" in combined or ext in EXTENSIONES_DATOS):
        familia = "estadisticas_economicas_otros"

    motivo = ""
    if ext not in EXTENSIONES_DATOS:
        motivo = f"extension no tabular {ext}"
    elif PATRON_DICCIONARIO.search(combined):
        motivo = "diccionario de base de datos, sin series"

    procesar = bool(familia) and ext in EXTENSIONES_DATOS and not motivo
    return {
        "familia": familia,
        "procesar": procesar,
        "es_formulario": False,
        "motivo": motivo,
    }


def read_manifest(docs_dir: Path) -> list[dict[str, str]]:
    """Lee data/documentos/manifiesto.csv como lista de diccionarios."""
    path = docs_dir / "manifiesto.csv"
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def build_catalog(
    docs_dir: Path,
    incluir_duplicados: bool = False,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Construye el catálogo clasificado por familia y el resumen estadístico."""
    rows = read_manifest(docs_dir)
    descargados = [r for r in rows if r.get("status") == "descargado"]
    stems_xlsx = {
        (Path(r["relpath"]).parent, Path(r["filename"]).stem.lower())
        for r in descargados
        if Path(r["filename"]).suffix.lower() in {".xlsx", ".xlsm"}
    }

    catalog: list[dict[str, Any]] = []
    for r in rows:
        relpath = r.get("relpath", "")
        filename = r.get("filename", "")
        ext = Path(filename).suffix.lower()
        info = classify(
            relpath=relpath,
            filename=filename,
            page_slug=r.get("page_slug", ""),
            source_page=r.get("source_page", ""),
            link_text=r.get("link_text", ""),
            status=r.get("status", "descargado"),
        )
        duplicado = False
        if (
            not incluir_duplicados
            and ext == ".ods"
            and (Path(relpath).parent, Path(filename).stem.lower()) in stems_xlsx
        ):
            duplicado = True
            info["procesar"] = False
            info["motivo"] = "ODS duplicado de XLSX"

        catalog.append(
            {
                "familia": info["familia"],
                "procesar": "si" if info["procesar"] else "no",
                "es_formulario": "si" if info["es_formulario"] else "no",
                "motivo": info["motivo"],
                "archivo": filename,
                "relpath": relpath,
                "extension": ext,
                "size_bytes": r.get("size_bytes", ""),
                "publicacion": parse_publication(
                    relpath=relpath,
                    filename=filename,
                    downloaded_at=r.get("downloaded_at", ""),
                    url=r.get("final_url") or r.get("url", ""),
                    link_text=r.get("link_text", ""),
                ),
                "requiere_conversion": "si" if ext in {".xls", ".xlsb", ".ods"} else "no",
                "duplicado": "si" if duplicado else "no",
                "sha256": r.get("sha256", ""),
                "status_descarga": r.get("status", ""),
                "page_slug": r.get("page_slug", ""),
            }
        )

    familias = Counter(r["familia"] for r in catalog if r["familia"] and r["procesar"] == "si")
    excluidos = Counter(r["motivo"] for r in catalog if r["procesar"] == "no" and r["motivo"])
    resumen = {
        "total_manifiesto": len(rows),
        "archivos_catalogo": len(catalog),
        "procesables": sum(1 for r in catalog if r["procesar"] == "si"),
        "formularios_excluidos": sum(1 for r in catalog if r["es_formulario"] == "si"),
        "duplicados_excluidos": sum(1 for r in catalog if r["duplicado"] == "si"),
        "otros_excluidos": sum(
            1
            for r in catalog
            if r["procesar"] == "no" and r["es_formulario"] == "no" and r["duplicado"] == "no"
        ),
        "motivos_exclusion": dict(sorted(excluidos.items())),
        "familias": dict(sorted(familias.items())),
    }
    return catalog, resumen


def write_catalog(catalog: list[dict[str, Any]], out_csv: Path) -> None:
    """Escribe el catálogo de familias en CSV UTF-8."""
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(catalog[0].keys()) if catalog else [
        "familia",
        "procesar",
        "es_formulario",
        "motivo",
        "archivo",
        "relpath",
        "extension",
        "size_bytes",
        "publicacion",
        "requiere_conversion",
        "duplicado",
        "sha256",
        "status_descarga",
        "page_slug",
    ]
    with out_csv.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(catalog)


def main() -> int:
    """Punto de entrada CLI para clasificar documentos INE en familias temáticas."""
    data_dir = Path(__file__).resolve().parents[4] / "data"
    parser = argparse.ArgumentParser(description="Clasifica documentos INE en familias de datos.")
    parser.add_argument("--docs", type=Path, default=data_dir / "documentos")
    parser.add_argument("--out", type=Path, default=data_dir / "familias" / "catalogo.csv")
    parser.add_argument(
        "--resumen", type=Path, default=data_dir / "familias" / "resumen_familias.json"
    )
    parser.add_argument(
        "--copia-catalogo", type=Path, default=data_dir / "familias_catalogo.csv"
    )
    parser.add_argument(
        "--copia-resumen", type=Path, default=data_dir / "familias_resumen.json"
    )
    parser.add_argument("--incluir-duplicados", action="store_true")
    args = parser.parse_args()

    catalog, resumen = build_catalog(args.docs, args.incluir_duplicados)
    write_catalog(catalog, args.out)
    args.resumen.parent.mkdir(parents=True, exist_ok=True)
    args.resumen.write_text(json.dumps(resumen, ensure_ascii=False, indent=2), encoding="utf-8")

    if args.copia_catalogo and args.copia_catalogo != args.out:
        args.copia_catalogo.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(args.out, args.copia_catalogo)
    if args.copia_resumen and args.copia_resumen != args.resumen:
        args.copia_resumen.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(args.resumen, args.copia_resumen)

    print(json.dumps(resumen, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
