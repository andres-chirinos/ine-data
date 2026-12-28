#!/usr/bin/env python3
"""Construye el linaje completo en ``datapackage.json`` y lo valida con datamesh-sdk.

Registra metadatos del paquete ``ine_bolivia_estadisticas``, los recursos de ANDA
(``anda_estudios``, ``anda_materiales``, ``anda_bitacora``), el catálogo
WordPress (``wp_catalogo``), el catálogo/resumen de familias
(``familias_catalogo``, ``familias_resumen``) y las 15 familias tabulares
normalizadas (``familia_<nombre>``).

Exige estrictamente que el 100% de los crudos citados por las familias tengan
puntero permanente válido en ``archivo.csv`` (``archive.org/download/`` o
``web.archive.org/web/``) y valida el grafo completo con ``DatasetLineageUseCase``.

    python3 ine_lineage.py
    python3 ine_lineage.py --mermaid linaje.mmd
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Any

import pandas as pd

KNOWLEDGE = Path(__file__).resolve().parents[3]
SCRIPTS = Path(__file__).resolve().parents[1]
_SDK = Path(
    os.environ.get(
        "DATAMESH_SDK",
        "/home/andreschirinos/Proyectos/datamesh-sdk/bindings/python",
    )
)
if _SDK.exists():
    sys.path.insert(0, str(_SDK))

PACKAGE_NAME = "ine_bolivia_estadisticas"
PREFIX = "familia_"

FAMILY_STEPS = [
    (
        "ine_families.py",
        "03_familias",
        "Clasifica documentos del INE en 15 familias temáticas y excluye formularios y diccionarios.",
    ),
    (
        "ine_tidy_families.py",
        "04_tidy",
        "Normaliza cada hoja tabular a panel tidy (long/wide/category) en CSV o Parquet.",
    ),
]

PACKAGE_SOURCES = [
    {
        "title": "Catálogo ANDA del INE Bolivia",
        "path": "https://anda.ine.gob.bo/index.php",
    },
    {
        "title": "Portal WordPress y Nextcloud del INE Bolivia",
        "path": "https://www.ine.gob.bo/",
    },
    {
        "title": "Bitácora de descarga libre de microdatos INE",
        "path": "https://www.ine.gob.bo/wp-integrate/vitacora_es/",
    },
]

PERMANENT_URL_PREFIXES = (
    "https://web.archive.org/web/",
    "https://archive.org/download/",
)


def sha256_file(path: Path) -> str:
    """Calcula el digest SHA-256 hexadecimal de un archivo."""
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_csv_rows(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    """Lee encabezados y filas de un CSV UTF-8."""
    if not path.exists():
        return [], []
    with path.open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        return list(reader.fieldnames or []), list(reader)


def is_permanent_archive_url(url: str) -> bool:
    """Verifica que la URL corresponda a un respaldo permanente en archive.org o Wayback."""
    return url.startswith(PERMANENT_URL_PREFIXES)


def make_transformation(
    folder: str,
    script_name: str,
    description: str,
    params: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Construye una entrada ``lineage.transformations`` con el SHA-256 real del script."""
    script_path = SCRIPTS / folder / script_name
    entry: dict[str, Any] = {
        "tool": script_name,
        "type": "python",
        "hash": f"sha256:{sha256_file(script_path)}",
        "description": description,
    }
    if params:
        entry["params"] = params
    return entry


def _resolve_data_dir(pkg_root: Path) -> Path:
    nested = pkg_root / "data"
    if nested.is_dir():
        return nested
    sibling = pkg_root.parent / "data"
    if sibling.is_dir():
        return sibling
    return nested


def build_tabular_metadata(path: Path, pkg_root: Path) -> dict[str, Any]:
    """Construye metadatos básicos (path, formato, tamaño, hash, filas, columnas) de un CSV o JSON."""
    suffix = path.suffix.lower()
    rel = os.path.relpath(path, pkg_root).replace("\\", "/")
    meta: dict[str, Any] = {
        "path": rel,
        "format": suffix.lstrip("."),
        "mediatype": "application/json" if suffix == ".json" else "text/csv",
        "bytes": path.stat().st_size,
        "hash": f"sha256:{sha256_file(path)}",
    }
    if suffix == ".csv":
        headers, rows = read_csv_rows(path)
        meta["rows"] = len(rows)
        meta["columns"] = len(headers)
        meta["schema"] = {"fields": [{"name": col, "type": "string"} for col in headers]}
    return meta


def build_core_resources(pkg_root: Path) -> list[dict[str, Any]]:
    """Construye los recursos de ANDA, catálogo WordPress y catálogo/resumen de familias."""
    data_dir = _resolve_data_dir(pkg_root)
    anda_trans = make_transformation(
        "01_anda",
        "ine_anda_scraper.py",
        "Consulta el catálogo ANDA, metadatos DDI JSON, materiales relacionados y bitácoras INE.",
    )
    wp_trans = make_transformation(
        "02_wordpress",
        "ine_wp_scraper.py",
        "Rastrea páginas y entradas WordPress del INE, cataloga enlaces y descarga tabulares.",
    )
    fam_trans = make_transformation(
        "03_familias",
        "ine_families.py",
        "Clasifica los documentos del manifiesto en 15 familias temáticas y genera el catálogo.",
    )

    specs = [
        (
            "anda_estudios",
            data_dir / "anda" / "estudios.csv",
            [
                {
                    "name": "API de búsqueda ANDA INE",
                    "url": "https://anda.ine.gob.bo/index.php/api/catalog/search",
                    "format": "json",
                },
                {
                    "name": "Metadatos DDI JSON ANDA INE",
                    "url": "https://anda.ine.gob.bo/index.php/metadata/export",
                    "format": "json",
                },
                {
                    "name": "Bitácora de microdatos INE",
                    "url": "https://www.ine.gob.bo/wp-integrate/vitacora_es/",
                    "format": "html",
                },
            ],
            [anda_trans],
        ),
        (
            "anda_materiales",
            data_dir / "anda" / "materiales_relacionados.csv",
            [
                {
                    "name": "Fichas y materiales relacionados ANDA INE",
                    "url": "https://anda.ine.gob.bo/index.php/catalog",
                    "format": "html",
                }
            ],
            [anda_trans],
        ),
        (
            "anda_bitacora",
            data_dir / "anda" / "bitacora_microdatos_ine.csv",
            [
                {
                    "name": "Bitácora de descarga libre INE",
                    "url": "https://www.ine.gob.bo/wp-integrate/vitacora_es/",
                    "format": "html",
                }
            ],
            [anda_trans],
        ),
        (
            "wp_catalogo",
            data_dir / "documentos" / "catalogo_wp.csv",
            [
                {
                    "name": "WordPress REST API INE (pages y posts)",
                    "url": "https://www.ine.gob.bo/wp-json/wp/v2",
                    "format": "json",
                }
            ],
            [wp_trans],
        ),
        (
            "familias_catalogo",
            data_dir / "familias_catalogo.csv",
            [
                {
                    "name": f"{PACKAGE_NAME}:wp_catalogo",
                    "dataset": PACKAGE_NAME,
                    "resource": "wp_catalogo",
                    "format": "csv",
                }
            ],
            [fam_trans],
        ),
        (
            "familias_resumen",
            data_dir / "familias_resumen.json",
            [
                {
                    "name": f"{PACKAGE_NAME}:familias_catalogo",
                    "dataset": PACKAGE_NAME,
                    "resource": "familias_catalogo",
                    "format": "csv",
                }
            ],
            [fam_trans],
        ),
    ]

    resources: list[dict[str, Any]] = []
    for name, path, sources, transformations in specs:
        if not path.is_file():
            raise FileNotFoundError(f"Recurso requerido no encontrado: {path}")
        res = {"name": name, **build_tabular_metadata(path, pkg_root)}
        res["lineage"] = {
            "sources": sources,
            "transformations": transformations,
        }
        resources.append(res)
    return resources


def _load_familia_schema_fields(pkg_root: Path) -> list[dict[str, Any]]:
    """Carga los 13 campos canónicos desde datasets/familia_datos.schema.json."""
    for candidate in (
        pkg_root / "datasets" / "familia_datos.schema.json",
        KNOWLEDGE / "datasets" / "familia_datos.schema.json",
    ):
        if candidate.is_file():
            doc = json.loads(candidate.read_text(encoding="utf-8"))
            fields = doc.get("fields")
            if isinstance(fields, list) and fields:
                return fields
    return []


def build_family_resource(
    fam_dir: Path,
    manifest: dict[str, dict[str, str]],
    archive: dict[str, str],
    pkg_root: Path,
) -> dict[str, Any]:
    """Construye un recurso ``familia_<nombre>`` exigiendo respaldo permanente por cada fuente."""
    parquet = fam_dir / "datos.parquet"
    datos = parquet if parquet.exists() else fam_dir / "datos.csv"
    is_parquet = datos.suffix == ".parquet"
    frame = (
        pd.read_parquet(datos, columns=["archivo", "serie_id"])
        if is_parquet
        else pd.read_csv(datos, dtype=str, usecols=["archivo", "serie_id"])
    )

    sources: list[dict[str, str]] = []
    for relpath in sorted(frame["archivo"].dropna().unique()):
        row = manifest.get(relpath, {})
        original = row.get("url", "")
        archive_url = archive.get(original, "")
        if not archive_url or not is_permanent_archive_url(archive_url):
            raise ValueError(
                f"Sin puntero permanente en archivo.csv para: {relpath} ({original})"
            )
        src_entry = {
            "name": relpath,
            "url": archive_url,
            "format": Path(relpath).suffix.lstrip(".").lower(),
            "hash": f"sha256:{row['sha256']}" if row.get("sha256") else "",
            "description": f"Original: {original}" if original else "",
        }
        sources.append({k: v for k, v in src_entry.items() if v})

    transformations = [
        make_transformation(folder, name, desc, params={"familia": fam_dir.name})
        for name, folder, desc in FAMILY_STEPS
    ]
    schema_fields = _load_familia_schema_fields(pkg_root)
    resource: dict[str, Any] = {
        "name": PREFIX + fam_dir.name,
        "path": os.path.relpath(datos, pkg_root).replace("\\", "/"),
        "format": "parquet" if is_parquet else "csv",
        "mediatype": "application/vnd.apache.parquet" if is_parquet else "text/csv",
        "bytes": datos.stat().st_size,
        "hash": f"sha256:{sha256_file(datos)}",
        "rows": len(frame),
        "columns": len(schema_fields) if schema_fields else 13,
        "series": int(frame["serie_id"].nunique()),
    }
    if schema_fields:
        resource["schema"] = {"fields": schema_fields}
    resource["lineage"] = {"sources": sources, "transformations": transformations}
    return resource


def build_package_document(
    pkg_root: Path,
    docs_dir: Path,
    familias_dir: Path,
    existing: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, Any]]]:
    """Construye el documento completo ``datapackage.json`` de manera idempotente."""
    _, man_rows = read_csv_rows(docs_dir / "manifiesto.csv")
    _, arch_rows = read_csv_rows(docs_dir / "archivo.csv")
    manifest = {r["relpath"]: r for r in man_rows}
    archive = {
        r["url"]: r["archive_url"]
        for r in arch_rows
        if r.get("status") == "archivado"
    }

    core_resources = build_core_resources(pkg_root)
    fam_dirs = sorted(
        {
            p.parent
            for p in (*familias_dir.glob("*/datos.parquet"), *familias_dir.glob("*/datos.csv"))
        }
    )
    family_resources = [
        build_family_resource(d, manifest, archive, pkg_root) for d in fam_dirs
    ]

    managed_names = {r["name"] for r in core_resources}
    preserved = []
    if existing:
        preserved = [
            r
            for r in existing.get("resources", [])
            if r.get("name") not in managed_names
            and not str(r.get("name", "")).startswith(PREFIX)
        ]

    pkg: dict[str, Any] = {
        "name": PACKAGE_NAME,
        "title": "Estadísticas Oficiales y Catálogo ANDA del INE Bolivia",
        "description": (
            "Catálogo ANDA de microdatos y documentación DDI, inventario WordPress "
            "de documentos públicos y 15 familias tabulares normalizadas del INE Bolivia "
            "con linaje completo hacia respaldos permanentes."
        ),
        "version": "1.0.0",
        "keywords": [
            "ine",
            "bolivia",
            "estadisticas",
            "anda",
            "microdatos",
            "familias-tabulares",
            "series-temporales",
        ],
        "license": "NOASSERTION",
        "spatial": {"country": "BO"},
        "sources": PACKAGE_SOURCES,
        "resources": [*core_resources, *preserved, *family_resources],
    }
    return pkg, core_resources, family_resources


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada CLI."""
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    data_root = KNOWLEDGE.parent / "data"
    ap.add_argument("--package", type=Path, default=KNOWLEDGE / "datapackage.json")
    ap.add_argument("--docs", type=Path, default=data_root / "documentos")
    ap.add_argument("--familias", type=Path, default=data_root / "familias")
    ap.add_argument("--mermaid", type=Path, default=None, help="Escribe el grafo en Mermaid")
    args = ap.parse_args(argv)

    root = args.package.parent
    existing = (
        json.loads(args.package.read_text(encoding="utf-8"))
        if args.package.exists()
        else None
    )
    pkg, core_resources, family_resources = build_package_document(
        root, args.docs, args.familias, existing=existing
    )
    args.package.write_text(
        json.dumps(pkg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    total_sources = sum(len(r["lineage"]["sources"]) for r in family_resources)
    archived_sources = sum(
        1
        for r in family_resources
        for s in r["lineage"]["sources"]
        if is_permanent_archive_url(s.get("url", ""))
    )
    print(
        f"core: {len(core_resources)} | familias: {len(family_resources)} | "
        f"fuentes crudas: {total_sources} | respaldo permanente: {archived_sources}"
    )

    from datamesh.usecases.dataset_lineage import DatasetLineageUseCase

    graph = DatasetLineageUseCase().build_graph(search_dirs=[str(root)])
    checked = [*core_resources, *family_resources]
    missing = [
        r["name"]
        for r in checked
        if not graph.upstream(f"{pkg['name']}:{r['name']}") and not graph.upstream(r["name"])
    ]
    print(f"grafo: {len(graph.nodes)} nodos, {len(graph.edges)} aristas, sin origen: {len(missing)}")
    if missing:
        print("sin origen aguas arriba:", ", ".join(missing), file=sys.stderr)
    if args.mermaid:
        args.mermaid.write_text(graph.to_mermaid(), encoding="utf-8")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
