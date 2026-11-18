"""Pruebas unitarias para ine_tidy_families.py."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pandas as pd
from unpivotr import Grid

MODULE_PATH = Path(__file__).resolve().parents[1] / "ine_tidy_families.py"
SPEC = importlib.util.spec_from_file_location("ine_tidy_families", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
tidy = importlib.util.module_from_spec(SPEC)
sys.modules["ine_tidy_families"] = tidy
SPEC.loader.exec_module(tidy)


def test_extract_month_year_matrix() -> None:
    rows = [
        [None, None, None, None, None],
        [None, "BOLIVIA: ÍNDICE DE PRECIOS AL CONSUMIDOR, 2024 - 2026", None, None, None],
        [None, "(Base 2016=100)", None, None, None],
        [None, "MES", 2024, 2025, 2026],
        [None, "Enero", 111.2, 124.5, 149.0],
        [None, "Febrero", 111.4, 126.1, 148.1],
        [None, "Marzo", 111.9, 128.3, 147.6],
        [None, "Abril", 112.5, 129.4, 147.8],
        [None, "Mayo", 113.2, 134.1, 150.9],
        [None, "Junio", 113.8, 141.1, 154.2],
    ]
    grid = Grid(rows, sheet_name="CUADRO 1.1")
    df, status = tidy.extract_sheet(
        grid=grid,
        row_styles={},
        familia="precios_ipc",
        archivo="ipc.xlsx",
        hoja="CUADRO 1.1",
        publicacion="2026-06-30",
        num_sheets=2,
        min_valores=3,
    )
    assert status == "ok"
    assert df is not None
    assert len(df) == 18
    assert df["serie_id"].nunique() == 1
    assert df["fecha"].min() == "2024-01-01"
    assert df["fecha"].max() == "2026-06-01"
    assert list(df.columns) == tidy.OUTPUT_COLUMNS


def test_extract_wide_merged_years_and_hierarchy() -> None:
    rows = [
        ["Cuadro N° 1", None, None, None, None, None],
        ["BOLIVIA: EMPLEO POR MES, 2024 - 2025", None, None, None, None, None],
        ["(En porcentaje)", None, None, None, None, None],
        ["INDICADOR", 2024, None, None, 2025, None],
        [None, "Octubre", "Noviembre", "Diciembre", "Enero", "Febrero"],
        ["TOTAL", 100.0, 100.0, 100.0, 100.0, 100.0],
        ["  Hombres", 55.0, 54.0, 53.0, 52.0, 51.0],
        ["HOMBRES", 200.0, 201.0, 202.0, 203.0, 204.0],
        ["  Hombres", 80.0, 81.0, 82.0, 83.0, 84.0],
    ]
    merged = [(4, 2, 4, 4), (4, 5, 4, 6)]
    styles = {(6, 1): (True, 1.0), (8, 1): (True, 1.0)}
    grid = Grid(rows, sheet_name="3.05", merged_ranges=merged)
    df, status = tidy.extract_sheet(
        grid=grid,
        row_styles=styles,
        familia="empleo_remuneraciones",
        archivo="3.05.xlsx",
        hoja="3.05",
        publicacion="2025-02-28",
        num_sheets=1,
        min_valores=3,
    )
    assert status == "ok"
    assert df is not None
    assert len(df) == 20
    assert df["serie_id"].nunique() == 4
    assert df["fecha"].min() == "2024-10-01"
    assert df["fecha"].max() == "2025-02-01"


def test_extract_long_year_group_and_annual_separation() -> None:
    rows = [
        ["BOLIVIA: PRODUCCIÓN DE GAS, 2024 - 2025", None, None],
        ["(En millones de m3)", None, None],
        ["PERIODO", "GAS NATURAL", "PETRÓLEO"],
        [2024, 1200.0, 500.0],
        ["Enero", 100.0, 40.0],
        ["Febrero", 110.0, 42.0],
        [2025, 1300.0, 520.0],
        ["Enero", 105.0, 41.0],
    ]
    grid = Grid(rows, sheet_name="H01")
    df, status = tidy.extract_sheet(
        grid=grid,
        row_styles={},
        familia="hidrocarburos_mineria",
        archivo="gas.xlsx",
        hoja="H01",
        publicacion="2025-01-01",
        num_sheets=1,
        min_valores=3,
    )
    assert status == "ok"
    assert df is not None
    # 2 series base + 2 series anuales (sin colisión 2024 anual vs Enero 2024)
    assert len(df) == 10
    assert df["serie_id"].nunique() == 4
    assert sorted(df["fecha"].unique()) == ["2024-01-01", "2024-02-01", "2025-01-01"]


def test_family_output_parquet_switch_and_resume(tmp_path: Path, monkeypatch: object) -> None:
    monkeypatch.setattr(tidy, "PARQUET_THRESHOLD_BYTES", 200)
    out_dir = tmp_path / "demo"
    out = tidy.FamilyOutput(out_dir, resume=False, keep_parts=False)
    df = pd.DataFrame(
        [
            {
                "familia": "demo",
                "archivo": "a.xlsx",
                "hoja": "H1",
                "serie_id": f"DEMO__S{i}",
                "serie": f"Serie {i} con texto suficientemente largo para superar umbral",
                "fecha": "2025-01-01",
                "periodo": "2025",
                "valor": float(i),
                "unidad": "u",
                "publicacion": "2025-01-01",
                "metodo": "wide",
                "fila": i,
                "columna": 2,
            }
            for i in range(1, 10)
        ]
    )
    out.add(df, "a.xlsx", "H1")
    out.record("a.xlsx", "H1", "ok", len(df), "wide")
    final_df, formato = out.finalize()
    assert formato == "parquet"
    assert (out_dir / "datos.parquet").exists()
    assert not (out_dir / "datos.csv").exists()
    assert len(final_df) == 9

    resumed = tidy.FamilyOutput(out_dir, resume=True, keep_parts=False)
    assert resumed.done("a.xlsx", "H1") is True
    assert resumed.frame is not None
    assert len(resumed.frame) == 9


def test_process_family_resume_preserves_counts(tmp_path: Path) -> None:
    import openpyxl

    docs_dir = tmp_path / "docs"
    rel = "crudos/test/demo.xlsx"
    xlsx_path = docs_dir / rel
    xlsx_path.parent.mkdir(parents=True)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "CUADRO 1"
    for row in [
        ["BOLIVIA: SERIE DEMO", None, None, None],
        ["(En unidades)", None, None, None],
        ["MES", 2024, 2025, 2026],
        ["Enero", 10.0, 11.0, 12.0],
        ["Febrero", 13.0, 14.0, 15.0],
        ["Marzo", 16.0, 17.0, 18.0],
        ["Abril", 19.0, 20.0, 21.0],
        ["Mayo", 22.0, 23.0, 24.0],
        ["Junio", 25.0, 26.0, 27.0],
    ]:
        ws.append(row)
    wb.save(xlsx_path)

    rows = [{"relpath": rel, "archivo": "demo.xlsx", "publicacion": "2026-06-30"}]
    out_root = tmp_path / "familias"
    cache_dir = out_root / ".cache"

    s1 = tidy._process_family(
        family="demo",
        files=rows,
        docs_dir=docs_dir,
        out_root=out_root,
        cache_dir=cache_dir,
        resume=False,
        force=True,
        convertir=True,
        keep_parts=False,
        min_valores=3,
        verbose=False,
    )
    assert s1["hojas_ok"] == 1
    assert s1["filas"] == 18

    s2 = tidy._process_family(
        family="demo",
        files=rows,
        docs_dir=docs_dir,
        out_root=out_root,
        cache_dir=cache_dir,
        resume=True,
        force=False,
        convertir=True,
        keep_parts=False,
        min_valores=3,
        verbose=False,
    )
    assert s2["hojas_ok"] == 1
    assert s2["filas"] == 18
    assert s2["series"] == 1
    assert s2["errores"] == 0
