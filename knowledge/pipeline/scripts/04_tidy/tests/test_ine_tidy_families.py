"""Pruebas unitarias para ine_tidy_families.py."""

from __future__ import annotations

from datetime import datetime
import importlib.util
import sys
from pathlib import Path

import pandas as pd

MODULE_PATH = Path(__file__).resolve().parents[1] / "ine_tidy_families.py"
SPEC = importlib.util.spec_from_file_location("ine_tidy_families", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
tidy = importlib.util.module_from_spec(SPEC)
sys.modules["ine_tidy_families"] = tidy
SPEC.loader.exec_module(tidy)

Grid = tidy.Grid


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


def test_parse_period_iso_datetime_and_no_runtime_year_default() -> None:
    # P1: ISO strings and datetime objects must keep exact month/day instead of collapsing to YYYY-01-01
    assert tidy.parse_period("2008-12-01 00:00:00") == "2008-12-01"
    assert tidy.parse_period("1992-07-01") == "1992-07-01"
    assert tidy.parse_period(datetime(2015, 11, 1, 0, 0)) == "2015-11-01"
    # P2: Yearless month/day-month labels MUST return None without default_year (never runtime year 2026)
    assert tidy.parse_period("Noviembre") is None
    assert tidy.parse_period("Diciembre") is None
    assert tidy.parse_period("15 de Octubre") is None
    assert tidy.parse_period("Noviembre", default_year=2017) == "2017-11-01"
    assert tidy.parse_period("15 de Octubre", default_year=2017) == "2017-10-15"


def test_extract_wide_excel_datetime_headers_trailing_months_and_bolivianos_unit() -> None:
    rows = [
        [None, None, None, None, None, None, None, None],
        ["COBIJA: PRECIOS PROMEDIO AL CONSUMIDOR, 2008 - 2017", None, None, None, None, None, None, None],
        ["En bolivianos por unidad de medida", None, None, None, None, None, None, None],
        [None, None, None, None, None, None, None, None],
        [
            "Variedad",
            "Descripcion",
            "Cantidad",
            "Unidad Medida",
            datetime(2017, 9, 1),
            datetime(2017, 10, 1),
            "Noviembre",
            "Diciembre",
        ],
        ["0111010101", "Pan corriente", 1.0, "UNIDAD(es)", 0.5, 0.5, 0.5, 0.5],
        ["0111030101", "Arroz (blanco mediano)", 1.0, "KILO(s)", 6.2, 6.15, 6.15, 6.1],
    ]
    grid = Grid(rows, sheet_name="Cobija")
    df, status = tidy.extract_sheet(
        grid=grid,
        row_styles={},
        familia="precios_ipc",
        archivo="PRECIOSPROMEDIO.xls",
        hoja="Cobija",
        publicacion="2017-12-31",
        num_sheets=9,
        min_valores=3,
    )
    assert status == "ok"
    assert df is not None
    # All 4 months x 2 products = 8 observations (no collapse onto 2017-01-01, no synthetic 2026)
    assert len(df) == 8
    assert sorted(df["fecha"].unique()) == [
        "2017-09-01",
        "2017-10-01",
        "2017-11-01",
        "2017-12-01",
    ]
    # M2: Currency preserved alongside packaging unit
    assert set(df["unidad"].unique()) == {"Bolivianos / UNIDAD(es)", "Bolivianos / KILO(s)"}


def test_extract_long_year_row_above_data_start_no_synthetic_2026() -> None:
    rows = [
        [None, None, None, None],
        [None, "BOLIVIA: ÍNDICE DEL COSTO DE LA CONSTRUCCIÓN, 2021 - 2022", None, None],
        [None, "Base Diciembre 2020 = 100", None, None],
        [None, "Periodo", "Mano de obra", "Materiales"],
        [None, None, None, None],
        [None, 2021, None, None],
        [None, "Enero", 100.0, 101.4],
        [None, "Julio", 100.2, 103.7],
        [None, "Diciembre", 100.2, 106.2],
        [None, 2022, None, None],
        [None, "Enero", 100.3, 106.7],
    ]
    grid = Grid(rows, sheet_name="Índices")
    df, status = tidy.extract_sheet(
        grid=grid,
        row_styles={},
        familia="construccion_vivienda",
        archivo="icc.xlsx",
        hoja="Índices",
        publicacion="2026-06-30",
        num_sheets=1,
        min_valores=3,
    )
    assert status == "ok"
    assert df is not None
    assert sorted(df["fecha"].unique()) == [
        "2021-01-01",
        "2021-07-01",
        "2021-12-01",
        "2022-01-01",
    ]
    assert not any(f.startswith("2026-") for f in df["fecha"])


def test_extract_long_repairs_consecutive_duplicate_year_block() -> None:
    rows = [
        [None, "BOLIVIA: VARIACIÓN MENSUAL TELECOMUNICACIONES, 2024 - 2026", None],
        [None, "(En porcentaje)", None],
        [None, "PERIODO", "ÍNDICE GENERAL"],
        [None, "2024(p)", 2.1],
        [None, "Diciembre", 0.5],
        [None, "2026(p)", 1.9],  # Upstream INE typo for 2025(p)
        [None, "Enero", -0.2],
        [None, "Diciembre", 1.4],
        [None, "2026(p)", 2.3],  # Real 2026(p)
        [None, "Enero", 0.1],
        [None, "Mayo", -1.6],
    ]
    grid = Grid(rows, sheet_name="Variacion mensual")
    df, status = tidy.extract_sheet(
        grid=grid,
        row_styles={},
        familia="transporte_comunicaciones",
        archivo="telecom.xlsx",
        hoja="Variacion mensual",
        publicacion="2026-08-31",
        num_sheets=1,
        min_valores=3,
    )
    assert status == "ok"
    assert df is not None
    assert "2025-12-01" in set(df["fecha"])
    assert "2026-12-01" not in set(df["fecha"])
    assert df["fecha"].max() == "2026-05-01"


def test_extract_category_year_section_reset_prevents_beni_leak_and_mojibake_and_footnotes() -> None:
    rows = [
        [None, "BOLIVIA: PADRÓN ELECTORAL POR ACTO ELECTORAL, 2013 - 2014", None, None, None, None],
        [None, "(En número de personas)", None, None, None, None],
        [None, "DESCRIPCIÓN", "Total", "Hombres", "Mujeres", "Nota"],
        [None, "2013 - Elecciones de gobernador o gobernadora en el departamento de Beni", None, None, None, None],
        [None, "Beni", 249639, 130301, 119338, "a"],
        [None, "2014 - Elecciones generales", None, None, None, None],
        [None, "Bolivia", 6635042, 3279719, 3355323, "k"],
        [None, "Pando", 66467, 36897, 29570, "m"],
        [None, "Area geograf\u00c3\u00adca urbana", 4000000, 1950000, 2050000, "o"],
    ]
    # Simulate Beni 2013 having indent=0 while 2014 Elecciones generales has indent=1
    styles = {
        (4, 2): (True, 0.0),
        (5, 2): (True, 0.0),
        (6, 2): (True, 1.0),
        (7, 2): (True, 0.0),
    }
    grid = Grid(rows, sheet_name="3.09.06.01")
    df, status = tidy.extract_sheet(
        grid=grid,
        row_styles=styles,
        familia="encuestas_sociales",
        archivo="3080601.xlsx",
        hoja="3.09.06.01",
        publicacion="2026-01-01",
        num_sheets=1,
        min_valores=3,
    )
    assert status == "ok"
    assert df is not None
    pando_series = df[df["serie"].str.contains("Pando")]["serie"].tolist()
    assert pando_series
    # Beni election header must NOT leak into 2014 Pando series
    assert all("Beni" not in s for s in pando_series)
    # Footnote letter column ('a', 'k', 'm', 'o') must NOT leak into series names
    assert not any(s.endswith((" | a", " | k", " | m", " | o")) for s in df["serie"])
    # Mojibake (\xc3\xad -> í) must be repaired cleanly
    assert any("Area geografíca urbana" in s for s in df["serie"])
    assert not any("Ã" in s for s in df["serie"])


def test_skip_sheet_excludes_chart_helper_sheets() -> None:
    assert tidy.SKIP_SHEET.search("Grafico 1990") is not None
    assert tidy.SKIP_SHEET.search("GRAFICO Movil") is not None
    assert tidy.SKIP_SHEET.search("Gráfico PIB") is not None
    assert tidy.SKIP_SHEET.search("Grafico_PIB") is not None
    assert tidy.SKIP_SHEET.search("Indice") is None


def test_is_pure_year_accepts_integer_floats_and_rejects_decimals() -> None:
    assert tidy._is_pure_year(1992) == 1992
    assert tidy._is_pure_year(1992.0) == 1992
    assert tidy._is_pure_year(2008.0) == 2008
    assert tidy._is_pure_year("2025(p)") == 2025
    assert tidy._is_pure_year(2008.5) is None
    assert tidy._is_pure_year(True) is None
    assert tidy._is_pure_year(float("nan")) is None


def test_float_year_month_year_matrix_and_long_annual_rows() -> None:
    # INDGENERAL.xls pattern: float year headers 1992.0..1994.0
    matrix_rows = [
        ["BOLIVIA: ÍNDICE GENERAL IPC, 1992 - 1994", None, None, None],
        ["(Base 1991 = 100)", None, None, None],
        ["MES", 1992.0, 1993.0, 1994.0],
        ["Enero", 101.0, 110.0, 120.0],
        ["Febrero", 102.0, 111.0, 121.0],
        ["Marzo", 103.0, 112.0, 122.0],
        ["Abril", 104.0, 113.0, 123.0],
        ["Mayo", 105.0, 114.0, 124.0],
        ["Junio", 106.0, 115.0, 125.0],
    ]
    df_mat, status_mat = tidy.extract_sheet(
        grid=Grid(matrix_rows, sheet_name="INDGRAL"),
        row_styles={},
        familia="precios_ipc",
        archivo="INDGENERAL.xls",
        hoja="INDGRAL",
        publicacion="2008-03-31",
        num_sheets=4,
        min_valores=3,
    )
    assert status_mat == "ok"
    assert df_mat is not None
    assert df_mat["serie_id"].nunique() == 1
    assert df_mat["fecha"].nunique() == 18
    assert not any(".0" in p for p in df_mat["periodo"])

    # Permisos de Construcción .xls pattern: float annual rows 2008.0, 2009.0 alongside monthly rows
    long_rows = [
        ["BOLIVIA: SUPERFICIE EN PERMISOS DE CONSTRUCCIÓN, 2008 - 2010", None, None],
        ["(En metros cuadrados)", None, None],
        ["PERIODO", "TOTAL", "OTROS"],
        [2008.0, 1200.0, 200.0],
        ["Enero", 100.0, 15.0],
        ["Febrero", 110.0, 18.0],
        [2009.0, 1300.0, 220.0],
        ["Enero", 105.0, 16.0],
        ["2010(p)", 1400.0, 240.0],
        ["Enero", 115.0, 19.0],
    ]
    df_long, status_long = tidy.extract_sheet(
        grid=Grid(long_rows, sheet_name="Permisos"),
        row_styles={},
        familia="construccion_vivienda",
        archivo="permisos.xls",
        hoja="Permisos",
        publicacion="2026-06-30",
        num_sheets=1,
        min_valores=3,
    )
    assert status_long == "ok"
    assert df_long is not None
    anual = df_long[df_long["serie"].str.endswith("| Anual")]
    assert len(anual) == 6  # 3 years (2008, 2009, 2010) x 2 series
    assert sorted(anual["fecha"].unique()) == ["2008-01-01", "2009-01-01", "2010-01-01"]
    assert not any(".0" in p for p in df_long["periodo"])


def test_load_xls_grids_coerces_integer_numbers_to_int(monkeypatch: object, tmp_path: Path) -> None:
    import types
    import xlrd

    class FakeCell:
        def __init__(self, ctype: int, value: object) -> None:
            self.ctype = ctype
            self.value = value
            self.xf_index = None

    class FakeSheet:
        nrows = 2
        ncols = 5
        merged_cells: list[tuple[int, int, int, int]] = []
        _data = [
            [
                FakeCell(xlrd.XL_CELL_TEXT, "MES"),
                FakeCell(xlrd.XL_CELL_NUMBER, 2008.0),
                FakeCell(xlrd.XL_CELL_NUMBER, 900.0),
                FakeCell(xlrd.XL_CELL_NUMBER, 12.5),
                FakeCell(xlrd.XL_CELL_EMPTY, ""),
            ],
            [
                FakeCell(xlrd.XL_CELL_TEXT, "Enero"),
                FakeCell(xlrd.XL_CELL_NUMBER, 1.0),
                FakeCell(xlrd.XL_CELL_BOOLEAN, 1),
                FakeCell(xlrd.XL_CELL_NUMBER, 0.75),
                FakeCell(xlrd.XL_CELL_BLANK, ""),
            ],
        ]

        def cell(self, r: int, c: int) -> FakeCell:
            return self._data[r][c]

    fake_wb = types.SimpleNamespace(
        datemode=0,
        xf_list=[],
        font_list=[],
        sheet_names=lambda: ["Hoja1"],
        sheet_by_name=lambda _n: FakeSheet(),
    )
    monkeypatch.setattr(xlrd, "open_workbook", lambda *_a, **_kw: fake_wb)
    loaded = tidy._load_xls_grids(tmp_path / "demo.xls")
    grid, _ = loaded["Hoja1"]
    assert grid.cell_value(1, 2) == 2008 and type(grid.cell_value(1, 2)) is int
    assert grid.cell_value(1, 3) == 900 and type(grid.cell_value(1, 3)) is int
    assert grid.cell_value(1, 4) == 12.5 and type(grid.cell_value(1, 4)) is float
    assert grid.cell_value(2, 2) == 1 and type(grid.cell_value(2, 2)) is int
    assert grid.cell_value(2, 3) is True
    assert grid.cell_value(1, 5) is None


def test_long_year_overrides_does_not_corrupt_biennial_or_repeated_year_tables() -> None:
    # Biennial repeated-year category table (2018, 2018, 2020, 2020, 2022, 2022)
    biennial_rows = [
        ["BOLIVIA: ENCUESTA BIENAL POR DEPARTAMENTO, 2018 - 2022", None, None],
        ["(En porcentaje)", None, None],
        ["AÑO", "DEPARTAMENTO", "TASA"],
        [2018, "La Paz", 10.0],
        [2018, "Santa Cruz", 12.0],
        [2020, "La Paz", 20.0],
        [2020, "Santa Cruz", 22.0],
        [2022, "La Paz", 30.0],
        [2022, "Santa Cruz", 32.0],
    ]
    df_bi, status_bi = tidy.extract_sheet(
        grid=Grid(biennial_rows, sheet_name="Bienal"),
        row_styles={},
        familia="encuestas_sociales",
        archivo="bienal.xlsx",
        hoja="Bienal",
        publicacion="2023-01-01",
        num_sheets=1,
        min_valores=3,
    )
    assert status_bi == "ok"
    assert df_bi is not None
    assert sorted(df_bi["fecha"].unique()) == ["2018-01-01", "2020-01-01", "2022-01-01"]

    # Repeated-year panel with AÑO + MES columns skipping 2021 (2020x3, 2022x3)
    panel_rows = [
        ["BOLIVIA: PANEL MENSUAL CON SALTO DE AÑO, 2020 - 2022", None, None],
        ["(En unidades)", None, None],
        ["AÑO", "MES", "VALOR"],
        [2020, "Ene", 10.0],
        [2020, "Feb", 11.0],
        [2020, "Mar", 12.0],
        [2022, "Ene", 20.0],
        [2022, "Feb", 21.0],
        [2022, "Mar", 22.0],
    ]
    panel_grid = Grid(panel_rows, sheet_name="Panel")
    assert tidy._long_year_overrides(panel_grid, 1, 4, 9) == {}
    df_pan, status_pan = tidy.extract_sheet(
        grid=panel_grid,
        row_styles={},
        familia="empleo_remuneraciones",
        archivo="panel.xlsx",
        hoja="Panel",
        publicacion="2023-01-01",
        num_sheets=1,
        min_valores=3,
    )
    assert status_pan == "ok"
    assert df_pan is not None
    assert len(df_pan) == 6
    assert sorted({f[:4] for f in df_pan["fecha"]}) == ["2020", "2022"]


def test_parse_period_dmy_single_digit_iso_and_calendar_validation() -> None:
    assert tidy.parse_period("15/02/2024") == "2024-02-15"
    assert tidy.parse_period("15-08-2023") == "2023-08-15"
    assert tidy.parse_period("2024-2-5") == "2024-02-05"
    assert tidy.parse_period("31 de Febrero 2024") is None
    assert tidy.parse_period("32/13/2025") is None
    assert tidy.parse_period("Semana 32/13/2025") is None
    assert tidy._month_from_token("MAYOR") is None
    assert tidy.parse_period("10 de Mayor 2024") != "2024-05-10"


def test_is_label_col_preserves_named_single_letter_dimension_column() -> None:
    rows = [
        ["BOLIVIA: EMPLEO POR SEXO, 2022 - 2024", None, None],
        ["(En porcentaje)", None, None],
        ["AÑO", "SEXO", "TASA"],
        [2022, "m", 52.0],
        [2022, "f", 48.0],
        [2023, "m", 51.5],
        [2023, "f", 48.5],
        [2024, "m", 51.0],
        [2024, "f", 49.0],
    ]
    df, status = tidy.extract_sheet(
        grid=Grid(rows, sheet_name="Sexo"),
        row_styles={},
        familia="empleo_remuneraciones",
        archivo="sexo.xlsx",
        hoja="Sexo",
        publicacion="2025-01-01",
        num_sheets=1,
        min_valores=3,
    )
    assert status == "ok"
    assert df is not None
    assert len(df) == 6
    assert df["serie_id"].nunique() == 2
    assert any(s.endswith(" | m") for s in df["serie"])
    assert any(s.endswith(" | f") for s in df["serie"])

    # Blank-headed footnote column (IDH merged-header pattern) must still be dropped
    idh_rows = [
        ["AMÉRICA LATINA: IDH, 2015", None, None, None, None, None, None],
        ["PAÍS", "IDH", None, "ESPERANZA", None, "INB", None],
        ["Chile", 0.847, "a", 81.9, "f", 21665.0, "l"],
        ["Argentina", 0.827, "c", 76.5, "k", 20945.0, "m"],
        ["Bolivia", 0.674, "g", 68.7, "n", 6155.0, "o"],
    ]
    merged = [(2, 2, 2, 3), (2, 4, 2, 5), (2, 6, 2, 7)]
    df_idh, status_idh = tidy.extract_sheet(
        grid=Grid(idh_rows, sheet_name="3.06.03.01", merged_ranges=merged),
        row_styles={},
        familia="encuestas_sociales",
        archivo="3060301.xlsx",
        hoja="3.06.03.01",
        publicacion="2016-01-01",
        num_sheets=1,
        min_valores=3,
    )
    assert status_idh == "ok"
    assert df_idh is not None
    assert not any(s.endswith((" | a", " | c", " | f", " | g", " | k", " | l", " | m", " | n", " | o")) for s in df_idh["serie"])


def test_currency_scale_unit_comunidad_clean_number_icc_variation_and_date_for_col() -> None:
    assert tidy._currency_from_unit("En US$ por tonelada") == "Dólares"
    assert tidy._currency_from_unit("En Bs. por kilo") == "Bolivianos"
    assert (
        tidy._combine_currency_unit("Toneladas", "Miles de bolivianos")
        == "Miles de bolivianos / Toneladas"
    )
    assert tidy._combine_currency_unit("Porcentaje", "En bolivianos") == "Porcentaje"
    assert tidy.clean_number("0,125") == 0.125
    assert tidy.clean_number("1,234") == 1234.0

    # "COMUNIDAD" header must NOT be misidentified as unit_col
    wide_rows = [
        ["BOLIVIA: PRODUCCIÓN POR COMUNIDAD, 2022 - 2024", None, None, None],
        ["(En bolivianos)", None, None, None],
        ["COMUNIDAD", 2022, 2023, 2024],
        ["Comunidad A", 100.0, 110.0, 120.0],
        ["Comunidad B", 200.0, 210.0, 220.0],
    ]
    df_com, status_com = tidy.extract_sheet(
        grid=Grid(wide_rows, sheet_name="Comunidades"),
        row_styles={},
        familia="agropecuaria_produccion",
        archivo="comunidad.xlsx",
        hoja="Comunidades",
        publicacion="2025-01-01",
        num_sheets=1,
        min_valores=3,
    )
    assert status_com == "ok"
    assert df_com is not None
    assert set(df_com["unidad"].unique()) == {"En bolivianos"}

    # ICC Variación_* sheets must get 'Porcentaje' instead of 'Base Diciembre 2020 = 100'
    icc_var_rows = [
        [None, "BOLIVIA: VARIACIÓN MENSUAL DEL ÍNDICE DEL COSTO DE LA CONSTRUCCIÓN, 2021 - 2022", None],
        [None, "Base Diciembre 2020 = 100", None],
        [None, "Periodo", "Materiales"],
        [None, 2021, None],
        [None, "Enero", -0.02],
        [None, "Febrero", 1.44],
        [None, "Marzo", 0.91],
    ]
    df_var, status_var = tidy.extract_sheet(
        grid=Grid(icc_var_rows, sheet_name="Variación_Mensual"),
        row_styles={},
        familia="construccion_vivienda",
        archivo="icc.xlsx",
        hoja="Variación_Mensual",
        publicacion="2026-06-30",
        num_sheets=4,
        min_valores=3,
    )
    assert status_var == "ok"
    assert df_var is not None
    assert set(df_var["unidad"].unique()) == {"Porcentaje"}

    # Super-header datetime on row 1 must not shadow leaf month on row 2 in _date_for_col
    hdr_grid = Grid(
        [
            ["INDICADOR", datetime(2024, 1, 1), None],
            [None, "Enero", "Febrero"],
        ],
        merged_ranges=[(1, 2, 1, 3)],
    )
    iso, _ = tidy._date_for_col(hdr_grid, [1, 2], 3, 3)
    assert iso == "2024-02-01"


