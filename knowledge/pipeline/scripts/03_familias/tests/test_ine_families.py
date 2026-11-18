"""Pruebas unitarias para ine_families.py."""

from __future__ import annotations

import csv
import importlib.util
import sys
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "ine_families.py"
SPEC = importlib.util.spec_from_file_location("ine_families", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
ine_families = importlib.util.module_from_spec(SPEC)
sys.modules["ine_families"] = ine_families
SPEC.loader.exec_module(ine_families)


def test_classify_families_and_exclusions() -> None:
    assert ine_families.classify(
        "crudos/estadisticas-de-flujo-de-viajeros-cuadros-estadisticos/1.Bolivia-Llegada de Viajeros Internacionales Por Modo de Transporte.xlsx",
        "1.Bolivia-Llegada de Viajeros Internacionales Por Modo de Transporte.xlsx",
        page_slug="estadisticas-de-flujo-de-viajeros-cuadros-estadisticos",
        source_page="https://www.ine.gob.bo/index.php/estadisticas-economicas/turismo/estadisticas-de-flujo-de-viajeros-cuadros-estadisticos/",
    )["familia"] == "turismo_servicios"

    form_res = ine_families.classify(
        "crudos/procedimientos-administrativos/FORMATO-INFORME-MENSUAL-EVENTUAL-2023.xlsx",
        "FORMATO-INFORME-MENSUAL-EVENTUAL-2023.xlsx",
        page_slug="procedimientos-administrativos",
    )
    assert form_res["procesar"] is False
    assert form_res["es_formulario"] is True

    dict_res = ine_families.classify(
        "crudos/bases-de-datos-exportaciones/DICCIONARIO BD-EXPORTACION.xlsx",
        "DICCIONARIO BD-EXPORTACION.xlsx",
        page_slug="bases-de-datos-exportaciones",
    )
    assert dict_res["familia"] == "comercio_exterior"
    assert dict_res["procesar"] is False
    assert dict_res["es_formulario"] is False


def test_parse_publication_extracts_dates_and_ranges() -> None:
    assert (
        ine_families.parse_publication(
            "crudos/nacional/Nal-2026_10_1_Bolivia.xlsx",
            "Nal-2026_10_1_Bolivia.xlsx",
        )
        == "2026-10-31"
    )
    assert (
        ine_families.parse_publication(
            "crudos/indice-global-de-actividad-economica-igae/01.01.xlsx",
            "01.01.xlsx",
            link_text="BOLIVIA: IGAE, ENERO-DICIEMBRE, 2023-2024(p)",
        )
        == "2024-12-31"
    )
    assert (
        ine_families.parse_publication(
            "crudos/agricultura/Bolivia - Produccion 1984 - 2025.xlsx",
            "Bolivia - Produccion 1984 - 2025.xlsx",
        )
        == "2025-01-01"
    )


def test_build_catalog_excludes_ods_duplicates(tmp_path: Path) -> None:
    docs = tmp_path / "documentos"
    docs.mkdir()
    manifest = docs / "manifiesto.csv"
    fieldnames = [
        "url",
        "final_url",
        "filename",
        "relpath",
        "size_bytes",
        "sha256",
        "content_type",
        "source_page",
        "source_title",
        "link_text",
        "page_slug",
        "downloaded_at",
        "status",
    ]
    rows = [
        {
            "url": "https://example.org/a.xlsx",
            "final_url": "https://example.org/a.xlsx",
            "filename": "cuadro_2025.xlsx",
            "relpath": "crudos/nacional/cuadro_2025.xlsx",
            "size_bytes": "100",
            "sha256": "aaa",
            "content_type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "source_page": "https://www.ine.gob.bo/index.php/nacional/",
            "source_title": "Nacional",
            "link_text": "IPC 2025",
            "page_slug": "nacional",
            "downloaded_at": "2026-11-18T00:00:00Z",
            "status": "descargado",
        },
        {
            "url": "https://example.org/a.ods",
            "final_url": "https://example.org/a.ods",
            "filename": "cuadro_2025.ods",
            "relpath": "crudos/nacional/cuadro_2025.ods",
            "size_bytes": "90",
            "sha256": "bbb",
            "content_type": "application/vnd.oasis.opendocument.spreadsheet",
            "source_page": "https://www.ine.gob.bo/index.php/nacional/",
            "source_title": "Nacional",
            "link_text": "IPC 2025",
            "page_slug": "nacional",
            "downloaded_at": "2026-11-18T00:00:00Z",
            "status": "descargado",
        },
    ]
    with manifest.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    catalog, resumen = ine_families.build_catalog(docs)
    assert resumen["total_manifiesto"] == 2
    assert resumen["procesables"] == 1
    assert resumen["duplicados_excluidos"] == 1
    assert catalog[1]["duplicado"] == "si"
    assert catalog[1]["procesar"] == "no"
