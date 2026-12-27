#!/usr/bin/env python3
"""Read-only exporter transforming repo-root data/ into compact JSON/CSV payloads for dashboard/public/data/.

Strictly read-only over data/ and knowledge/. Produces domain-clean, jargon-free
Spanish datasets for the Astro 5 + Observable JS editorial explorer.
"""

from __future__ import annotations

import csv
import json
import re
import shutil
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import pyarrow.parquet as pq

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = REPO_ROOT / "data"
OUT_DIR = REPO_ROOT / "dashboard" / "public" / "data"

FAMILY_META: dict[str, dict[str, str]] = {
    "precios_ipc": {"nombre": "Precios e IPC", "categoria": "economía"},
    "comercio_exterior": {"nombre": "Comercio exterior", "categoria": "economía"},
    "empleo_remuneraciones": {"nombre": "Empleo y salarios", "categoria": "social"},
    "agropecuaria_produccion": {"nombre": "Agropecuaria", "categoria": "territorial"},
    "construccion_vivienda": {"nombre": "Construcción y vivienda", "categoria": "economía"},
    "medio_ambiente_clima": {"nombre": "Medio ambiente y clima", "categoria": "territorial"},
    "turismo_servicios": {"nombre": "Turismo y servicios", "categoria": "economía"},
    "demografia_salud_educacion": {"nombre": "Demografía, salud y educación", "categoria": "social"},
    "transporte_comunicaciones": {"nombre": "Transporte y comunicaciones", "categoria": "territorial"},
    "hidrocarburos_mineria": {"nombre": "Hidrocarburos y minería", "categoria": "economía"},
    "encuestas_sociales": {"nombre": "Encuestas sociales", "categoria": "social"},
    "cuentas_nacionales_pib": {"nombre": "Cuentas nacionales y PIB", "categoria": "economía"},
    "atencion_usuario": {"nombre": "Atención al usuario", "categoria": "social"},
    "matrices_insumo_producto": {"nombre": "Insumo-producto", "categoria": "economía"},
    "industria_manufacturera": {"nombre": "Industria manufacturera", "categoria": "economía"},
}

ACCESS_META: dict[str, tuple[str, str]] = {
    "libre_directo": ("Descarga libre", "Libre"),
    "libre_redatam": ("Consulta en línea", "Libre"),
    "pedible_login_publico": ("Cuenta gratuita", "Pedible"),
    "pedible_solicitud_ine": ("Solicitud formal", "Pedible"),
    "pedible_licencia": ("Licencia externa", "Pedible"),
}

COLLECTION_LABELS: dict[str, str] = {
    "ENCUESTAS": "Encuestas",
    "REGISTROS_ESTADISTICOS": "Registros estadísticos",
    "CENSOS": "Censos",
    "INDICADORES": "Indicadores",
    "ESTADISTICAS_AGREGADAS": "Estadísticas agregadas",
    "central": "Colección central",
}

DEPT_RULES: list[tuple[str, str, str, re.Pattern[str]]] = [
    ("01", "Chuquisaca", "CHQ", re.compile(r"\bchuquisaca\b|\bsucre\b", re.I)),
    ("02", "La Paz", "LPZ", re.compile(r"\bla\s+paz\b|\bel\s+alto\b", re.I)),
    ("03", "Cochabamba", "CBB", re.compile(r"\bcochabamba\b", re.I)),
    ("04", "Oruro", "ORU", re.compile(r"\boruro\b", re.I)),
    ("05", "Potosí", "PTS", re.compile(r"\bpotos[ií]\b", re.I)),
    ("06", "Tarija", "TJA", re.compile(r"\btarija\b", re.I)),
    ("07", "Santa Cruz", "SCZ", re.compile(r"\bsanta\s+cruz\b", re.I)),
    ("08", "Beni", "BEN", re.compile(r"\bbeni\b|\btrinidad\b", re.I)),
    ("09", "Pando", "PND", re.compile(r"\bpando\b|\bcobija\b", re.I)),
]


def detect_department(text: str) -> tuple[str, str] | None:
    for code, name, _sigla, pattern in DEPT_RULES:
        if pattern.search(text):
            return code, name
    return None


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


def load_family_rows(slug: str, selected_ids: set[str]) -> dict[str, list[dict[str, Any]]]:
    """Read time-series points for selected series IDs from a family CSV or Parquet file."""
    fam_dir = DATA_DIR / "familias" / slug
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


def main() -> None:
    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    tables_dir = OUT_DIR / "tables"
    samples_dir = OUT_DIR / "series_samples"
    tables_dir.mkdir(parents=True, exist_ok=True)
    samples_dir.mkdir(parents=True, exist_ok=True)

    # 1. Load ANDA studies & materials
    estudios_raw = read_csv_dicts(DATA_DIR / "anda" / "estudios.csv")
    materiales_raw = read_csv_dicts(DATA_DIR / "anda" / "materiales_relacionados.csv")
    bitacora_raw = read_csv_dicts(DATA_DIR / "anda" / "bitacora_microdatos_ine.csv")

    acceso_counts: dict[str, dict[str, Any]] = {}
    coleccion_counts: Counter[str] = Counter()
    estudios_clean: list[dict[str, Any]] = []
    total_variables = 0
    estudios_libres = 0
    estudios_pedibles = 0

    for row in estudios_raw:
        acc_code = row.get("estado_acceso", "").strip()
        acc_label, acc_group = ACCESS_META.get(acc_code, ("Otro", "Pedible"))
        col_raw = row.get("repositoryid", "").strip()
        col_label = COLLECTION_LABELS.get(col_raw, col_raw or "General")
        n_vars = int(row.get("n_variables") or 0)
        n_files = int(row.get("n_archivos_datos") or 0)
        n_mats = int(row.get("n_materiales") or 0)
        y_start = int(row.get("year_start") or 0)
        y_end = int(row.get("year_end") or 0)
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
        estudios_clean.append(
            {
                "id": row.get("id", ""),
                "codigo": row.get("idno", ""),
                "titulo": row.get("title", ""),
                "coleccion": col_label,
                "periodo": periodo,
                "anio_inicio": y_start,
                "anio_fin": y_end,
                "acceso": acc_label,
                "grupo": acc_group,
                "archivos": n_files,
                "variables": n_vars,
                "materiales": n_mats,
                "cobertura": row.get("cobertura", "") or "Nacional",
                "unidad": row.get("unidad_analisis", "") or "No declarada",
                "resumen": (row.get("resumen", "") or "")[:600],
                "url_ficha": row.get("url_ficha", ""),
                "accion": row.get("accion_acceso", ""),
            }
        )

    materiales_clean: list[dict[str, Any]] = []
    for row in materiales_raw:
        materiales_clean.append(
            {
                "estudio": row.get("study_title", ""),
                "codigo": row.get("idno", ""),
                "titulo": row.get("title", ""),
                "seccion": row.get("section", "") or "Otros materiales",
                "formato": row.get("format_hint", "") or "Documento",
                "tamano": row.get("size_hint", "") or "—",
                "url": row.get("download_url", ""),
            }
        )

    # 2. Load consolidated series catalog & family summaries
    series_raw = read_csv_dicts(DATA_DIR / "familias" / "catalogo_series.csv")
    resumen_familias = json.loads(
        (DATA_DIR / "familias" / "resumen_familias_datos.json").read_text(encoding="utf-8")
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
        }
        for code, name, sigla, _ in DEPT_RULES
    }
    fam_dept_counts: Counter[str] = Counter()
    fam_series_buckets: dict[str, list[dict[str, Any]]] = defaultdict(list)
    year_series_counts: Counter[int] = Counter()
    total_obs = 0

    for row in series_raw:
        slug = row.get("familia", "").strip()
        meta = FAMILY_META.get(slug, {"nombre": slug.replace("_", " ").title(), "categoria": "economía"})
        n_obs = int(row.get("n_observaciones") or 0)
        total_obs += n_obs
        serie_label = row.get("serie", "").strip()
        p_ini = (row.get("primera_fecha") or "").strip()
        p_fin = (row.get("ultima_fecha") or "").strip()

        dept_hit = detect_department(serie_label)
        dept_name = ""
        if dept_hit:
            dcode, dept_name = dept_hit
            dept_totals[dcode]["series"] += 1
            dept_totals[dcode]["observaciones"] += n_obs
            dept_totals[dcode]["familias"][slug] += 1
            fam_dept_counts[slug] += 1

        if len(p_ini) >= 4 and len(p_fin) >= 4 and p_ini[:4].isdigit() and p_fin[:4].isdigit():
            y0 = max(1980, int(p_ini[:4]))
            y1 = min(2026, int(p_fin[:4]))
            if y0 <= y1:
                for yr in range(y0, y1 + 1):
                    year_series_counts[yr] += 1

        fam_series_buckets[slug].append(
            {
                "id": row.get("serie_id", ""),
                "familia_slug": slug,
                "familia": meta["nombre"],
                "nombre": serie_label,
                "unidad": (row.get("unidad") or "").strip() or "Según cuadro",
                "inicio": p_ini,
                "fin": p_fin,
                "observaciones": n_obs,
                "departamento": dept_name,
            }
        )

    # Build family summary list
    familias_summary: list[dict[str, Any]] = []
    featured_series_catalog: list[dict[str, Any]] = []
    for slug, meta in FAMILY_META.items():
        items = fam_series_buckets.get(slug, [])
        rm = resumen_map.get(slug, {})
        obs_count = sum(x["observaciones"] for x in items)
        fechas_ini = [x["inicio"] for x in items if x["inicio"]]
        fechas_fin = [x["fin"] for x in items if x["fin"]]
        familias_summary.append(
            {
                "slug": slug,
                "nombre": meta["nombre"],
                "categoria": meta["categoria"],
                "series": len(items),
                "observaciones": obs_count,
                "archivos": int(rm.get("archivos") or 0),
                "hojas": int(rm.get("hojas_ok") or 0),
                "inicio": min(fechas_ini)[:4] if fechas_ini else "—",
                "fin": max(fechas_fin)[:4] if fechas_fin else "—",
                "series_departamentales": fam_dept_counts.get(slug, 0),
            }
        )

        # Select top 36 richest dated time series per family for interactive /series/ explorer
        dated = [x for x in items if x["inicio"] and x["fin"] and x["observaciones"] >= 4]
        dated.sort(key=lambda x: (-x["observaciones"], x["nombre"]))
        if len(dated) < 12:
            fallback = sorted(items, key=lambda x: (-x["observaciones"], x["nombre"]))
            seen = {x["id"] for x in dated}
            for item in fallback:
                if item["id"] not in seen:
                    dated.append(item)
                    seen.add(item["id"])
                if len(dated) >= 24:
                    break
        selected = dated[:36]
        selected_ids = {x["id"] for x in selected}
        pts_map = load_family_rows(slug, selected_ids)

        kept_selected = []
        for item in selected:
            pts = pts_map.get(item["id"], [])
            if pts:
                kept_selected.append(item)
        featured_series_catalog.extend(kept_selected)
        write_json(
            samples_dir / f"{slug}.json",
            {
                "familia": meta["nombre"],
                "slug": slug,
                "series": {item["id"]: pts_map[item["id"]] for item in kept_selected},
            },
        )

    familias_summary.sort(key=lambda x: -x["observaciones"])

    # 3. Territory payload (9 departments)
    territorio_deptos = []
    for code, name, sigla, _ in DEPT_RULES:
        d = dept_totals[code]
        por_familia = {
            slug: int(d["familias"].get(slug, 0))
            for slug in FAMILY_META
            if d["familias"].get(slug, 0) > 0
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
            }
        )

    familias_territoriales = [
        {"slug": f["slug"], "nombre": f["nombre"], "series": f["series_departamentales"]}
        for f in familias_summary
        if f["series_departamentales"] > 0
    ]
    familias_territoriales.sort(key=lambda x: -x["series"])

    # 4. Write clean thematic CSVs for /datos/ explorer & downloads (zero jargon column names)
    write_csv(
        tables_dir / "familias_resumen.csv",
        ["Familia", "Categoría", "Series", "Observaciones", "Cuadros", "Inicio", "Fin", "Series departamentales"],
        [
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
        ],
    )
    write_csv(
        tables_dir / "estudios_anda.csv",
        ["Código", "Título", "Colección", "Período", "Acceso", "Grupo", "Variables", "Materiales", "Cobertura"],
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
            for e in estudios_clean
        ],
    )
    write_csv(
        tables_dir / "materiales_anda.csv",
        ["Código", "Estudio", "Documento", "Sección", "Formato", "Tamaño", "Enlace"],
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
            for m in materiales_clean
        ],
    )
    write_csv(
        tables_dir / "bitacora_descargas.csv",
        ["Base", "Año", "Código asociado", "Enlace"],
        [
            {
                "Base": r.get("nombre_base", ""),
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
        [
            {
                "Familia": s["familia"],
                "Serie": s["nombre"],
                "Departamento": s["departamento"] or "Nacional",
                "Unidad": s["unidad"],
                "Inicio": s["inicio"],
                "Fin": s["fin"],
                "Observaciones": s["observaciones"],
            }
            for s in featured_series_catalog
        ],
    )
    write_csv(
        tables_dir / "cobertura_departamental.csv",
        ["Departamento", "Sigla", "Series", "Observaciones", "Familias activas"],
        [
            {
                "Departamento": d["departamento"],
                "Sigla": d["sigla"],
                "Series": d["series"],
                "Observaciones": d["observaciones"],
                "Familias activas": d["familias_activas"],
            }
            for d in territorio_deptos
        ],
    )

    datasets_index = [
        {
            "id": "familias_resumen",
            "titulo": "Resumen de familias estadísticas",
            "categoria": "series",
            "descripcion": "Cobertura consolidada de las 15 familias temáticas con cantidad de series, observaciones y años cubiertos.",
            "filas": len(familias_summary),
            "archivo": "tables/familias_resumen.csv",
            "columnas_principales": ["Familia", "Categoría", "Series", "Observaciones", "Inicio", "Fin"],
        },
        {
            "id": "series_destacadas",
            "titulo": "Catálogo de series destacadas",
            "categoria": "series",
            "descripcion": "Selección de series históricas representativas de las 15 familias temáticas con desagregación territorial y unidades.",
            "filas": len(featured_series_catalog),
            "archivo": "tables/series_destacadas.csv",
            "columnas_principales": ["Familia", "Serie", "Departamento", "Inicio", "Fin", "Observaciones"],
        },
        {
            "id": "cobertura_departamental",
            "titulo": "Cobertura por departamento",
            "categoria": "territorio",
            "descripcion": "Distribución de series estadísticas y observaciones en los nueve departamentos de Bolivia.",
            "filas": len(territorio_deptos),
            "archivo": "tables/cobertura_departamental.csv",
            "columnas_principales": ["Departamento", "Series", "Observaciones", "Familias activas"],
        },
        {
            "id": "estudios_anda",
            "titulo": "Estudios de microdatos del archivo nacional",
            "categoria": "catalogo",
            "descripcion": "Inventario completo de 121 censos, encuestas y registros estadísticos con modalidad de acceso y conteo de variables.",
            "filas": len(estudios_clean),
            "archivo": "tables/estudios_anda.csv",
            "columnas_principales": ["Código", "Título", "Colección", "Período", "Acceso", "Variables"],
        },
        {
            "id": "materiales_anda",
            "titulo": "Cuestionarios y documentación técnica",
            "categoria": "catalogo",
            "descripcion": "805 cuestionarios, metodologías y reportes públicos asociados a los estudios estadísticos.",
            "filas": len(materiales_clean),
            "archivo": "tables/materiales_anda.csv",
            "columnas_principales": ["Estudio", "Documento", "Sección", "Formato", "Tamaño"],
        },
        {
            "id": "bitacora_descargas",
            "titulo": "Bases de descarga libre",
            "categoria": "catalogo",
            "descripcion": "Listado de 55 bases de encuestas publicadas para descarga directa en el portal institucional.",
            "filas": len(bitacora_raw),
            "archivo": "tables/bitacora_descargas.csv",
            "columnas_principales": ["Base", "Año", "Código asociado"],
        },
    ]

    # 5. Global search index (jargon-free)
    search_items: list[dict[str, str]] = []
    for f in familias_summary:
        search_items.append(
            {
                "tipo": "Familia",
                "titulo": f["nombre"],
                "subtitulo": f"{f['series']:,} series · {f['observaciones']:,} observaciones ({f['inicio']}–{f['fin']})",
                "href": f"series/?familia={f['slug']}",
            }
        )
    for d in territorio_deptos:
        search_items.append(
            {
                "tipo": "Departamento",
                "titulo": d["departamento"],
                "subtitulo": f"{d['series']:,} series en {d['familias_activas']} familias temáticas",
                "href": f"territorio/?depto={d['codigo']}",
            }
        )
    for e in estudios_clean:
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
                "subtitulo": f"{ds['filas']:,} registros · {ds['descripcion']}",
                "href": f"datos/?tabla={ds['id']}",
            }
        )

    timeline = [
        {"anio": yr, "series": year_series_counts[yr]}
        for yr in range(1980, 2027)
        if year_series_counts[yr] > 0
    ]

    write_json(
        OUT_DIR / "summary.json",
        {
            "kpis": {
                "total_series": len(series_raw),
                "total_observaciones": total_obs,
                "total_familias": len(familias_summary),
                "total_estudios": len(estudios_clean),
                "estudios_libres": estudios_libres,
                "estudios_pedibles": estudios_pedibles,
                "total_materiales": len(materiales_clean),
                "total_variables": total_variables,
                "series_departamentales": sum(d["series"] for d in territorio_deptos),
                "departamentos": len(territorio_deptos),
            },
            "familias": familias_summary,
            "acceso": sorted(acceso_counts.values(), key=lambda x: -x["estudios"]),
            "colecciones": [
                {"coleccion": k, "estudios": v} for k, v in coleccion_counts.most_common()
            ],
            "timeline": timeline,
        },
    )
    write_json(
        OUT_DIR / "territorio.json",
        {
            "departamentos": territorio_deptos,
            "familias": familias_territoriales,
        },
    )
    write_json(OUT_DIR / "series_catalog.json", featured_series_catalog)
    write_json(OUT_DIR / "catalogo_anda.json", estudios_clean)
    write_json(OUT_DIR / "materiales_anda.json", materiales_clean)
    write_json(OUT_DIR / "datasets_index.json", datasets_index)
    write_json(OUT_DIR / "search_index.json", search_items)

    print(
        f"Exported explorer data to {OUT_DIR}: "
        f"{len(familias_summary)} families, {len(featured_series_catalog)} featured series, "
        f"{len(estudios_clean)} studies, {len(materiales_clean)} materials, {len(search_items)} search items."
    )


if __name__ == "__main__":
    main()
