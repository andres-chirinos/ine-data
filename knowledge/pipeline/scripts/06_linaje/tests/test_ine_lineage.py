from __future__ import annotations

import csv
import importlib.util
import json
import sys
from pathlib import Path

import pandas as pd
import pytest

SCRIPT_PATH = Path(__file__).resolve().parents[1] / "ine_lineage.py"
SPEC = importlib.util.spec_from_file_location("ine_lineage", SCRIPT_PATH)
assert SPEC and SPEC.loader
ine_lineage = importlib.util.module_from_spec(SPEC)
sys.modules["ine_lineage"] = ine_lineage
SPEC.loader.exec_module(ine_lineage)


def _setup_fixture_bundle(tmp_path: Path, archive_url: str) -> tuple[Path, Path, Path]:
    pkg_root = tmp_path / "knowledge"
    anda = pkg_root / "data" / "anda"
    docs = pkg_root / "data" / "documentos"
    fam = pkg_root / "data" / "familias" / "precios_ipc"
    anda.mkdir(parents=True)
    docs.mkdir(parents=True)
    fam.mkdir(parents=True)

    (anda / "estudios.csv").write_text("id,idno\n1,BOL-1\n", encoding="utf-8")
    (anda / "materiales_relacionados.csv").write_text("study_id,material_id\n1,10\n", encoding="utf-8")
    (anda / "bitacora_microdatos_ine.csv").write_text("source_url,option_value\nhttps://x,1\n", encoding="utf-8")
    (docs / "catalogo_wp.csv").write_text("url,page_slug\nhttps://ine.test/x.xlsx,ipc\n", encoding="utf-8")
    (pkg_root / "data" / "familias_catalogo.csv").write_text("familia,archivo\nprecios_ipc,x.xlsx\n", encoding="utf-8")
    (pkg_root / "data" / "familias_resumen.json").write_text('{"procesables": 1}\n', encoding="utf-8")

    with (docs / "manifiesto.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["url", "relpath", "sha256", "status"])
        w.writeheader()
        w.writerow({"url": "https://ine.test/x.xlsx", "relpath": "crudos/ipc/x.xlsx", "sha256": "abc123", "status": "descargado"})

    with (docs / "archivo.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["url", "relpath", "sha256", "archive_url", "snapshot", "status", "archived_at"])
        w.writeheader()
        if archive_url:
            w.writerow({
                "url": "https://ine.test/x.xlsx",
                "relpath": "crudos/ipc/x.xlsx",
                "sha256": "abc123",
                "archive_url": archive_url,
                "snapshot": "",
                "status": "archivado",
                "archived_at": "2026-11-18T00:00:00+00:00",
            })

    pd.DataFrame(
        {"archivo": ["crudos/ipc/x.xlsx"], "serie_id": ["s1"], "valor": [1.0]}
    ).to_parquet(fam / "datos.parquet", index=False)

    return pkg_root, docs, pkg_root / "data" / "familias"


def test_build_package_document_succeeds_with_permanent_archive(tmp_path: Path) -> None:
    pkg_root, docs, fams = _setup_fixture_bundle(
        tmp_path, "https://archive.org/download/ine-documentos-respaldo-20261118/abc123.xlsx"
    )
    pkg, core, fam_res = ine_lineage.build_package_document(pkg_root, docs, fams)
    assert pkg["name"] == "ine_bolivia_estadisticas"
    assert len(core) == 6
    assert len(fam_res) == 1
    assert fam_res[0]["name"] == "familia_precios_ipc"
    assert fam_res[0]["format"] == "parquet"
    assert fam_res[0]["lineage"]["sources"][0]["url"].startswith("https://archive.org/download/")

    pkg_path = pkg_root / "datapackage.json"
    pkg_path.write_text(json.dumps(pkg), encoding="utf-8")

    if importlib.util.find_spec("datamesh") is not None:
        from datamesh.usecases.dataset_lineage import DatasetLineageUseCase

        graph = DatasetLineageUseCase().build_graph(search_dirs=[str(pkg_root)])
        for r in [*core, *fam_res]:
            assert graph.upstream(f"{pkg['name']}:{r['name']}") or graph.upstream(r["name"])


def test_build_package_document_raises_when_pointer_missing(tmp_path: Path) -> None:
    pkg_root, docs, fams = _setup_fixture_bundle(tmp_path, "")
    with pytest.raises(ValueError, match="Sin puntero permanente"):
        ine_lineage.build_package_document(pkg_root, docs, fams)


def test_build_package_document_raises_when_url_not_permanent(tmp_path: Path) -> None:
    pkg_root, docs, fams = _setup_fixture_bundle(tmp_path, "https://ine.test/x.xlsx")
    with pytest.raises(ValueError, match="Sin puntero permanente"):
        ine_lineage.build_package_document(pkg_root, docs, fams)
