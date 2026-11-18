"""Unit tests for ine_wp_scraper.py."""

from __future__ import annotations

import csv
import importlib.util
import sys
from pathlib import Path
from unittest.mock import MagicMock

MODULE_PATH = Path(__file__).resolve().parents[1] / "ine_wp_scraper.py"
SPEC = importlib.util.spec_from_file_location("ine_wp_scraper", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
scraper = importlib.util.module_from_spec(SPEC)
sys.modules["ine_wp_scraper"] = scraper
SPEC.loader.exec_module(scraper)


def test_classify_and_normalize_urls() -> None:
    assert scraper.classify_and_normalize_url(
        "http://nube.ine.gob.bo/index.php/s/POWVT4ZqvMZUIBl"
    ) == (
        "https://nube.ine.gob.bo/index.php/s/POWVT4ZqvMZUIBl/download",
        "nextcloud",
        "",
        "",
        "",
    )
    assert scraper.classify_and_normalize_url(
        "https://nube.ine.gob.bo/index.php/s/AqQUa9H344926zj/download"
    ) == (
        "https://nube.ine.gob.bo/index.php/s/AqQUa9H344926zj/download",
        "nextcloud",
        "",
        "",
        "",
    )
    assert scraper.classify_and_normalize_url(
        "https://www.ine.gob.bo/index.php/descarga/405/matrices-de-insumo-producto/44573/matriz.xlsx"
    ) == (
        "https://www.ine.gob.bo/index.php/descarga/405/matrices-de-insumo-producto/44573/matriz.xlsx",
        "wp_file_download",
        "matrices-de-insumo-producto",
        "matriz.xlsx",
        ".xlsx",
    )
    assert (
        scraper.classify_and_normalize_url(
            "https://www.ine.gob.bo/index.php/descarga/wpfdcat/405/matrices"
        )
        is None
    )
    assert scraper.classify_and_normalize_url(
        "/wp-content/uploads/2025/01/cuadro_resumen.CSV"
    ) == (
        "https://www.ine.gob.bo/wp-content/uploads/2025/01/cuadro_resumen.CSV",
        "wp_upload",
        "",
        "cuadro_resumen.CSV",
        ".csv",
    )


def test_extract_links_prefers_descriptive_text_over_descargar() -> None:
    item = scraper._parse_wp_item(
        "page",
        {
            "id": 10,
            "slug": "pib-anual",
            "title": {"rendered": "PIB &amp; Cuentas"},
            "link": "https://www.ine.gob.bo/index.php/pib-anual/",
            "parent": 0,
            "modified_gmt": "2026-01-01T00:00:00",
            "content": {
                "rendered": (
                    '<a href="https://www.ine.gob.bo/index.php/descarga/1/pib/2/cuadro.xlsx">Descargar</a>'
                    '<a href="https://www.ine.gob.bo/index.php/descarga/1/pib/2/cuadro.xlsx">Cuadro PIB 2025</a>'
                    '<a href="https://nube.ine.gob.bo/index.php/s/ABC123">Serie Histórica</a>'
                )
            },
        },
    )
    links = scraper.extract_links_from_item(item)
    assert len(links) == 2
    assert links[0].page_title == "PIB & Cuentas"
    assert links[0].link_text == "Cuadro PIB 2025"
    assert links[1].url == "https://nube.ine.gob.bo/index.php/s/ABC123/download"


def test_resolve_tabular_metadata_rfc5987_and_rejections() -> None:
    ok, fname, ct = scraper.resolve_tabular_metadata(
        "https://nube.ine.gob.bo/index.php/s/POWVT4ZqvMZUIBl/download",
        "",
        {
            "Content-Type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "Content-Disposition": (
                "attachment; filename*=UTF-8''1.%20%C3%8Dndice%20PIB.XLSX; "
                'filename="fallback.xlsx"'
            ),
        },
        "https://nube.ine.gob.bo/index.php/s/POWVT4ZqvMZUIBl/download",
    )
    assert ok is True
    assert fname == "1. Índice PIB.XLSX"
    assert ct == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

    ok_pdf, _, _ = scraper.resolve_tabular_metadata(
        "https://nube.ine.gob.bo/index.php/s/XYZ/download",
        "",
        {
            "Content-Type": "application/pdf",
            "Content-Disposition": 'attachment; filename="metodologia.pdf"',
        },
        "https://nube.ine.gob.bo/index.php/s/XYZ/download",
    )
    assert ok_pdf is False

    ok_html, _, _ = scraper.resolve_tabular_metadata(
        "https://nube.ine.gob.bo/index.php/s/BAD/download",
        "cuadro.xlsx",
        {"Content-Type": "text/html; charset=utf-8"},
        "https://nube.ine.gob.bo/index.php/s/BAD/download",
    )
    assert ok_html is False


def test_round_robin_and_resume(tmp_path: Path) -> None:
    outdir = tmp_path / "documentos"
    existing_file = outdir / "crudos" / "alpha" / "a1.xlsx"
    existing_file.parent.mkdir(parents=True, exist_ok=True)
    existing_file.write_bytes(b"PK\x03\x04dummy")

    manifest_path = outdir / "manifiesto.csv"
    with manifest_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=scraper.MANIFEST_FIELDS)
        writer.writeheader()
        writer.writerow(
            {
                "url": "https://nube.ine.gob.bo/index.php/s/A1/download",
                "final_url": "https://nube.ine.gob.bo/index.php/s/A1/download",
                "filename": "a1.xlsx",
                "relpath": "crudos/alpha/a1.xlsx",
                "size_bytes": 9,
                "sha256": "deadbeef",
                "content_type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                "source_page": "https://www.ine.gob.bo/alpha",
                "source_title": "Alpha",
                "link_text": "A1",
                "page_slug": "alpha",
                "downloaded_at": "2026-11-18T00:00:00Z",
                "status": "descargado",
            }
        )

    entries = [
        scraper.CatalogEntry(
            url="https://nube.ine.gob.bo/index.php/s/A1/download",
            origen_tipo="nextcloud",
            page_id=1,
            page_slug="alpha",
            page_title="Alpha",
            page_url="https://www.ine.gob.bo/alpha",
            link_text="A1",
            categoria_slug="",
            filename_hint="",
            extension_hint="",
        ),
        scraper.CatalogEntry(
            url="https://nube.ine.gob.bo/index.php/s/B1/download",
            origen_tipo="nextcloud",
            page_id=2,
            page_slug="beta",
            page_title="Beta",
            page_url="https://www.ine.gob.bo/beta",
            link_text="B1",
            categoria_slug="",
            filename_hint="",
            extension_hint="",
        ),
    ]

    mock_session = MagicMock()
    head_resp = MagicMock(
        status_code=200,
        url="https://nube.ine.gob.bo/index.php/s/B1/download",
        headers={
            "Content-Type": "text/csv",
            "Content-Disposition": 'attachment; filename="b1.csv"',
        },
    )
    get_resp = MagicMock(
        status_code=200,
        url="https://nube.ine.gob.bo/index.php/s/B1/download",
        headers={
            "Content-Type": "text/csv",
            "Content-Disposition": 'attachment; filename="b1.csv"',
        },
    )
    get_resp.iter_content.return_value = [b"col1,col2\n1,2\n"]
    get_ctx = MagicMock()
    get_ctx.__enter__.return_value = get_resp
    get_ctx.__exit__.return_value = False
    mock_session.head.return_value = head_resp
    mock_session.get.return_value = get_ctx

    rows, stats = scraper.run_round_robin_downloads(
        session=mock_session,
        catalog_entries=entries,
        outdir=outdir,
        max_files=2,
        resume=True,
        dry_run=False,
        delay=0.0,
    )
    assert len(rows) == 2
    assert stats["resumed_skipped"] == 1
    assert stats["newly_downloaded"] == 1
    assert (outdir / "crudos" / "beta" / "b1.csv").is_file()
    mock_session.head.assert_called_once()
