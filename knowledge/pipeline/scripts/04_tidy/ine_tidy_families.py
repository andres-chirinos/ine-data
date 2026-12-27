from __future__ import annotations

import argparse
import calendar
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any

_UNPIVOTR_SRC = Path(
    os.environ.get("UNPIVOTR_SRC", "/home/andreschirinos/Proyectos/unpivotr-clone/src")
)
if _UNPIVOTR_SRC.exists():
    sys.path.insert(0, str(_UNPIVOTR_SRC))

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "03_familias"))

import math
import unicodedata

import openpyxl
import pandas as pd
from ine_families import build_catalog, write_catalog

try:
    from unpivotr import Grid, TableFlattener, clean_number, parse_date, to_slug
    from unpivotr.coercers import SPANISH_MONTHS
except ImportError:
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

    def to_slug(text: Any) -> str:
        decomposed = unicodedata.normalize("NFKD", str(text or ""))
        ascii_str = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
        cleaned = re.sub(r"[^\w\s-]", "", ascii_str, flags=re.ASCII)
        return re.sub(r"[-\s_]+", "_", cleaned.upper()).strip("_")

    def clean_number(value: Any) -> float | None:
        if value is None or isinstance(value, (bool, date, datetime)):
            return None
        if isinstance(value, (int, float)):
            fval = float(value)
            return None if (math.isnan(fval) or math.isinf(fval)) else fval
        if not isinstance(value, str):
            return None
        s = value.strip()
        if not s or s.lower() in {"-", "–", "—", "n.d.", "nd", "s.d.", "sd", "...", "..", "n/a", "na", "p"}:
            return None
        s = re.sub(r"^(?:Bs\.?|USD|\$)\s*", "", s, flags=re.IGNORECASE)
        s = s.rstrip("%").strip()
        if not s:
            return None
        if "," in s and "." in s:
            if s.rfind(",") > s.rfind("."):
                s = s.replace(".", "").replace(",", ".")
            else:
                s = s.replace(",", "")
        elif "," in s:
            if re.fullmatch(r"[+-]?[1-9]\d{0,2}(?:,\d{3})+", s):
                s = s.replace(",", "")
            elif s.count(",") == 1:
                s = s.replace(",", ".")
            else:
                return None
        elif "." in s and re.fullmatch(r"[+-]?[1-9]\d{0,2}(?:\.\d{3}){2,}", s):
            s = s.replace(".", "")
        try:
            fval = float(s)
        except ValueError:
            return None
        return None if (math.isnan(fval) or math.isinf(fval)) else fval

    def parse_date(value: Any, default_year: int | None = None) -> str | None:
        if value is None:
            return None
        if isinstance(value, datetime):
            return value.date().isoformat()
        if isinstance(value, date):
            return value.isoformat()
        text = str(value).strip()
        if not text:
            return None
        m = re.match(r"^(19\d{2}|20\d{2})-(\d{1,2})-(\d{1,2})(?:[T\s].*)?$", text)
        if m:
            y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
            try:
                return date(y, mo, d).isoformat()
            except ValueError:
                return None
        m = re.match(r"^(\d{1,2})[/-](\d{1,2})[/-](19\d{2}|20\d{2})$", text)
        if m:
            d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
            try:
                return date(y, mo, d).isoformat()
            except ValueError:
                return None
        upper = text.upper()
        ym = re.search(r"(?<!\d)(19\d{2}|20\d{2})(?!\d)", upper)
        yr = int(ym.group(1)) if ym else default_year
        if yr:
            for key, mes in SPANISH_MONTHS.items():
                if re.search(rf"\b{key}\b", upper):
                    return f"{yr:04d}-{mes:02d}-01"
        return None

    class Grid:
        """Representación bidimensional 1-indexada de una hoja de cálculo."""

        def __init__(
            self,
            rows: list[Any],
            sheet_name: str = "",
            merged_ranges: list[tuple[int, int, int, int]] | None = None,
        ) -> None:
            self._rows = [tuple(r) for r in rows]
            self.sheet_name = sheet_name
            self.merged_ranges = list(merged_ranges or [])
            self.max_row = len(self._rows)
            self.max_col = max((len(r) for r in self._rows), default=0)

        def cell_value(self, row: int, col: int) -> Any:
            if 1 <= row <= self.max_row:
                r = self._rows[row - 1]
                if 1 <= col <= len(r):
                    return r[col - 1]
            return None

    @dataclass
    class _CellContext:
        row: int
        col: int
        value: float
        grid: Grid

    class TableFlattener:
        """Aplana celdas numéricas de un Grid a un DataFrame tidy."""

        def __init__(self, name: str) -> None:
            self.name = name
            self._grid: Grid | None = None
            self._bounds: tuple[int, int, int, int] | None = None
            self._filters: list[Any] = []
            self._bindings: dict[str, Any] = {}
            self._pk: list[str] = []
            self._on_dup: str = "keep_last"

        def from_grid(self, grid: Grid) -> TableFlattener:
            self._grid = grid
            return self

        def data_bounds(self, r1: int, c1: int, r2: int, c2: int) -> TableFlattener:
            self._bounds = (r1, c1, r2, c2)
            return self

        def filter(self, predicate: Any) -> TableFlattener:
            self._filters.append(predicate)
            return self

        def bind(self, column: str, fn: Any) -> TableFlattener:
            self._bindings[column] = fn
            return self

        def primary_key(self, *cols: str) -> TableFlattener:
            self._pk = list(cols)
            return self

        def on_duplicate(self, strategy: str) -> TableFlattener:
            self._on_dup = strategy
            return self

        def to_dataframe(self, include_coords: bool = True) -> pd.DataFrame:
            assert self._grid is not None
            grid = self._grid
            r1, c1, r2, c2 = self._bounds or (1, 1, grid.max_row, grid.max_col)
            records: list[dict[str, Any]] = []
            for r in range(r1, r2 + 1):
                for c in range(c1, c2 + 1):
                    num = clean_number(grid.cell_value(r, c))
                    if num is None:
                        continue
                    ctx = _CellContext(row=r, col=c, value=num, grid=grid)
                    if any(not pred(ctx) for pred in self._filters):
                        continue
                    rec: dict[str, Any] = {"valor": num}
                    for col_name, fn in self._bindings.items():
                        rec[col_name] = fn(ctx)
                    if include_coords:
                        rec["_row"] = r
                        rec["_col"] = c
                    records.append(rec)
            if not records:
                return pd.DataFrame()
            frame = pd.DataFrame(records)
            if self._pk:
                keep = "first" if self._on_dup == "keep_first" else "last"
                frame = frame.drop_duplicates(subset=self._pk, keep=keep).reset_index(drop=True)
            return frame

PARQUET_THRESHOLD_BYTES = 45 * 1024 * 1024

SKIP_SHEET = re.compile(
    r"^(?:inicio|portada|contenido|tabla\s+de\s+contenido|metodolog|"
    r"notas?\s+t[eé]cnic|formulario|instrucciones|(?<![A-Za-z])gr[aá]ficos?(?![A-Za-z]))",
    re.IGNORECASE,
)
FORM_WORDS = re.compile(
    r"(formulario|para\s+llenado|llenar\s+exclusiv|\bfirma\b|señores|senores|proponente|datos\s+del\s+solicitante)",
    re.IGNORECASE,
)
FOOTNOTE_ROW_RE = re.compile(
    r"^(?:fuente\s*:|notas?\s*:|nota\s+de\s+advertencia|elaboraci[oó]n\s*:|"
    r"\(\*\)|\([0-9]+\)\s*:|\([a-z]\)\s*:|el\s+(?:a[ñn]o|periodo)\s+\d{4}\s+considera|"
    r"debido\s+a\s+las\s+medidas|coeficiente\s+de\s+variaci[oó]n\s+superior|"
    r"se\s+refiere\s+a)",
    re.IGNORECASE,
)
TITLE_META_RE = re.compile(
    r"^(?:cuadro\s+n[°º.]?|tabla\s+n[°º.]?|fecha\s+de\s+publicaci[oó]n|"
    r"\(en\s+[^)]+\)|\(base\s+[^)]+\)|\(índice\s+[^)]+\)|\(indice\s+[^)]+\)|"
    r"\(\d{4}\s*=\s*100\)|año\s+de\s+referencia|expresado\s+en\b)",
    re.IGNORECASE,
)
ISO_DATE_RE = re.compile(
    r"^(19\d{2}|20\d{2})-(\d{1,2})-(\d{1,2})(?:[T\s]\d{2}:\d{2}(?::\d{2})?(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?)?$"
)
DMY_DATE_RE = re.compile(r"^(\d{1,2})[/-](\d{1,2})[/-](19\d{2}|20\d{2})$")
YEAR_SECTION_RE = re.compile(r"^(19\d{2}|20\d{2})\s*[-–:]\s*\S+")
FOOTNOTE_MARKER_RE = re.compile(r"^[a-z](?:\s*,\s*[a-z])*$")
FOOTNOTE_HEADER_RE = re.compile(
    r"^(?:notas?|llamadas?|fuentes?|ref(?:erencias?)?|obs(?:ervaciones?)?)(?:\s*\d+|\s*[:.])?$",
    re.IGNORECASE,
)
NON_PRICE_UNIT_RE = re.compile(
    r"\b(?:porcentaje|tasa|índice|indice|variaci[oó]n|ratio|raz[oó]n|puntos?\s+porcentual)\b",
    re.IGNORECASE,
)
SCALE_PREFIX_RE = re.compile(r"\b(miles\s+de|millones\s+de)\b", re.IGNORECASE)
VARIATION_SHEET_RE = re.compile(
    r"(?:^variaci[oó]n(?:[_\s]|$)|^var%|\bvariaci[oó]n\s+(?:mensual|acumulada|anual|a\s+12\s+meses|porcentual)\b)",
    re.IGNORECASE,
)
BASE_INDEX_UNIT_RE = re.compile(r"^base\s+[^=%]{2,40}=\s*100$", re.IGNORECASE)
MOJIBAKE_SEQ_RE = re.compile(r"[\xC2-\xC3][\x80-\xBF]")
YEAR_RE = re.compile(r"(?<!\d)(19\d{2}|20\d{2})(?!\d)")
DATE_HEADER_RE = re.compile(
    r"^(DESDE|HASTA|PERIODO|PERÍODO|FECHA|AÑO|ANIO|GESTI[OÓ]N|GESTII[OÓ]N|MES|MESES)$",
    re.IGNORECASE,
)
MONTH_LABEL_RE = re.compile(
    r"^(ENE(?:RO)?|FEB(?:RERO)?|MAR(?:ZO)?|ABR(?:IL)?|MAY(?:O)?|JUN(?:IO)?|"
    r"JUL(?:IO)?|AGO(?:STO)?|SEP(?:TIEMBRE)?|SET(?:IEMBRE)?|OCT(?:UBRE)?|"
    r"NOV(?:IEMBRE)?|DIC(?:IEMBRE)?)(?:\s*\(\d+\))?$",
    re.IGNORECASE,
)
QUARTER_RE = re.compile(
    r"(?:(19\d{2}|20\d{2})\s*[-_ ]?\s*([1-4])\s*[TQ])|"
    r"(?:([1-4])\s*[TQ]\s*[-_ ]?\s*(19\d{2}|20\d{2}))|"
    r"\bT\s*([1-4])\b",
    re.IGNORECASE,
)
TRIM_RE = re.compile(
    r"\b(?:TRIM(?:ESTRE)?\.?\s*(I{1,3}|IV|1|2|3|4)|"
    r"(I{1,3}|IV|1|2|3|4)\s*[°º.]?\s*TRIM(?:ESTRE)?\.?)\b",
    re.IGNORECASE,
)
WEEK_RE = re.compile(
    r"SEM(?:ANA)?\s*(?:DEL|N[°º]?)?\s*(\d{1,2})[/-](\d{1,2})[/-](\d{4})",
    re.IGNORECASE,
)
WEEK_YEAR_RE = re.compile(
    r"SEM(?:ANA)?\s*(?:N[°º]?)?\s*(\d{1,2})[\s_-]+(?:DE\s*)?(19\d{2}|20\d{2})",
    re.IGNORECASE,
)
MONTH_RANGE_RE = re.compile(
    r"\b([A-ZÁÉÍÓÚ]{3,10})\s*[-–]\s*([A-ZÁÉÍÓÚ]{3,10})\s*(?:DE\s*)?(19\d{2}|20\d{2})",
    re.IGNORECASE,
)
QUARTER_END = {1: "03-31", 2: "06-30", 3: "09-30", 4: "12-31"}
ROMAN_QUARTER = {"I": 1, "II": 2, "III": 3, "IV": 4}
EXTRA_SPANISH_MONTHS = {**SPANISH_MONTHS, "SETIEMBRE": 9}

DEFAULT_UNITS = {
    "precios_ipc": "Índice / %",
    "matrices_insumo_producto": "Miles de bolivianos",
    "cuentas_nacionales_pib": "Miles de bolivianos",
}
OUTPUT_COLUMNS = [
    "familia",
    "archivo",
    "hoja",
    "serie_id",
    "serie",
    "fecha",
    "periodo",
    "valor",
    "unidad",
    "publicacion",
    "metodo",
    "fila",
    "columna",
]


def _ne(value: Any) -> bool:
    return value is not None and str(value).strip() != ""


def _fix_mojibake(text: str) -> str:
    """Repara secuencias UTF-8 decodificadas erróneamente como Latin-1 (ej. 'geografÃ\xadca')."""
    if "Ã" not in text and "Â" not in text:
        return text

    def _repl(match: re.Match[str]) -> str:
        chunk = match.group(0)
        try:
            return chunk.encode("latin-1").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            return chunk

    return MOJIBAKE_SEQ_RE.sub(_repl, text)


def _clean_str(value: Any) -> str:
    return re.sub(r"\s+", " ", _fix_mojibake(str(value or ""))).strip()


def _is_text(value: Any) -> bool:
    return _ne(value) and clean_number(value) is None


def _is_label(value: Any) -> bool:
    return _is_text(value) and not re.fullmatch(r"[\s\-–—_.]+", str(value))


def _fmt_date(value: Any) -> str | None:
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    return None


def _month_from_token(token: str) -> int | None:
    upper = token.strip().rstrip(".").upper()
    if upper in EXTRA_SPANISH_MONTHS:
        return EXTRA_SPANISH_MONTHS[upper]
    if len(upper) >= 3:
        for key, mes in EXTRA_SPANISH_MONTHS.items():
            if len(key) >= 4 and key.startswith(upper):
                return mes
    return None


def parse_period(value: Any, default_year: int | None = None) -> str | None:
    """Convierte fechas, meses, trimestres o años en formato ISO YYYY-MM-DD."""
    if value is None:
        return None
    if isinstance(value, float) and not (math.isfinite(value) and value.is_integer()):
        return None
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        yr_num = int(value)
        if 1950 <= yr_num <= 2035:
            return f"{yr_num:04d}-01-01"
        return None
    exact = _fmt_date(value)
    if exact:
        return exact
    text = _clean_str(value)
    if not text:
        return None
    iso_match = ISO_DATE_RE.match(text)
    if iso_match:
        yr_num, mo_num, day_num = (
            int(iso_match.group(1)),
            int(iso_match.group(2)),
            int(iso_match.group(3)),
        )
        try:
            return date(yr_num, mo_num, day_num).isoformat()
        except ValueError:
            return None
    dmy_match = DMY_DATE_RE.match(text)
    if dmy_match:
        day_num, mo_num, yr_num = (
            int(dmy_match.group(1)),
            int(dmy_match.group(2)),
            int(dmy_match.group(3)),
        )
        try:
            return date(yr_num, mo_num, day_num).isoformat()
        except ValueError:
            return None
    if re.fullmatch(r"\d{4}", text):
        yr_num = int(text)
        return f"{yr_num:04d}-01-01" if 1950 <= yr_num <= 2035 else None
    upper = text.upper()
    year_match = YEAR_RE.search(upper)
    year = int(year_match.group(1)) if year_match else default_year

    quarter = QUARTER_RE.search(upper)
    if quarter:
        y = int(quarter.group(1) or quarter.group(4) or year or 0)
        q = int(quarter.group(2) or quarter.group(3) or quarter.group(5) or 0)
        if y and 1 <= q <= 4:
            return f"{y}-{QUARTER_END[q]}"

    trim = TRIM_RE.search(upper)
    if trim and year:
        raw_q = (trim.group(1) or trim.group(2) or "").upper()
        q = ROMAN_QUARTER.get(raw_q) or (int(raw_q) if raw_q.isdigit() else 0)
        if 1 <= q <= 4:
            return f"{year}-{QUARTER_END[q]}"

    week = WEEK_RE.search(upper)
    if week:
        d, m, y = week.groups()
        try:
            return date(int(y), int(m), int(d)).isoformat()
        except ValueError:
            return None
    week_year = WEEK_YEAR_RE.search(upper)
    if week_year:
        try:
            return date.fromisocalendar(int(week_year.group(2)), int(week_year.group(1)), 1).isoformat()
        except ValueError:
            return None

    day_month = re.search(
        r"\b(\d{1,2})\s*(?:de|[-/])\s*([A-ZÁÉÍÓÚ]{3,10})(?:\s*(?:de|[-/])?\s*(19\d{2}|20\d{2}))?",
        upper,
        re.IGNORECASE,
    )
    if day_month:
        day, month_name, year_text = day_month.groups()
        mes = _month_from_token(month_name)
        if mes:
            y = int(year_text) if year_text else default_year
            if y:
                try:
                    return date(y, mes, int(day)).isoformat()
                except ValueError:
                    return None
            return None

    month_range = MONTH_RANGE_RE.search(upper)
    if month_range:
        mes = _month_from_token(month_range.group(2))
        if mes:
            yr = int(month_range.group(3))
            last = calendar.monthrange(yr, mes)[1]
            return f"{yr:04d}-{mes:02d}-{last:02d}"

    # Año-Mes explícito o solo mes en español usando year detectado (nunca asumir año de ejecución)
    if MONTH_LABEL_RE.match(upper):
        mes = _month_from_token(re.sub(r"\(\d+\)", "", upper))
        if mes and year:
            return f"{year:04d}-{mes:02d}-01"
        return None

    # Rango de años o año con sufijo (ej. "1983-1984", "2015a", "2024(p)")
    if year_match:
        for key, mes in EXTRA_SPANISH_MONTHS.items():
            if re.search(rf"\b{key}\b", upper):
                return f"{int(year_match.group(1)):04d}-{mes:02d}-01"
        return f"{int(year_match.group(1)):04d}-01-01"

    if year is None:
        return None
    return parse_date(text, default_year=year)


def _parse_period_for_detection(value: Any) -> str | None:
    """Variante solo para detección de layout que reconoce encabezados de mes sin año."""
    parsed = parse_period(value)
    if parsed:
        return parsed
    text = _clean_str(value).upper()
    if MONTH_LABEL_RE.match(text):
        return parse_period(value, default_year=2000)
    return None


def _specificity(value: Any, parsed: str | None) -> int:
    if not parsed:
        return 0
    text = str(value).upper()
    if re.search(r"\d{1,2}[/-]\d{1,2}[/-]\d{4}", text) or "SEM" in text:
        return 3
    if re.search(
        r"\b(T[1-4]|TRIM|ENE|FEB|MAR|ABR|MAY|JUN|JUL|AGO|SEP|SET|OCT|NOV|DIC)\b", text
    ):
        return 2
    if YEAR_RE.search(text):
        return 1
    return 1


def _period_like(value: Any) -> bool:
    if not _ne(value):
        return False
    text = _clean_str(value).upper()
    if MONTH_LABEL_RE.match(text):
        return True
    if parse_period(value):
        return True
    return bool(
        re.fullmatch(r"T\s*[1-4]", text)
        or TRIM_RE.search(text)
        or re.fullmatch(r"(?:I{1,3}|IV)", text)
    )


def _is_pure_year(value: Any) -> int | None:
    """Devuelve el año si la celda representa solo un año (ej. 2017, 2017.0, '2024(p)', '2026⁽ᵖ⁾'), si no None."""
    if not _ne(value) or isinstance(value, (date, datetime, bool)):
        return None
    if isinstance(value, float):
        if not (math.isfinite(value) and value.is_integer()):
            return None
        value = int(value)
    text = _clean_str(value)
    cleaned = re.sub(
        r"(?:\s*\([a-z0-9]+\)|\s*⁽[a-z0-9ᵖ]+⁾|\s*\*)+$",
        "",
        text,
        flags=re.IGNORECASE,
    ).strip()
    if re.fullmatch(r"(19\d{2}|20\d{2})", cleaned):
        yr = int(cleaned)
        return yr if 1950 <= yr <= 2035 else None
    return None


def _is_period_header_cell(value: Any) -> bool:
    """True si la celda parece un encabezado de periodo conciso (no métrica ni dato decimal)."""
    if not _ne(value) or isinstance(value, bool):
        return False
    if isinstance(value, (date, datetime)):
        return True
    if isinstance(value, float) and not value.is_integer():
        return False
    if isinstance(value, (int, float)):
        return 1950 <= int(value) <= 2035
    text = _clean_str(value)
    if re.match(r"^(?:19\d{2}|20\d{2})\s*[-–]\s*", text):
        return True
    if len(text) > 24:
        return False
    return _period_like(text)


def _header_value(grid: Grid, row: int, col: int) -> Any:
    value = grid.cell_value(row, col)
    if _ne(value):
        return value
    for r1, c1, r2, c2 in grid.merged_ranges:
        if r1 <= row <= r2 and c1 <= col <= c2:
            return grid.cell_value(r1, c1)
    return None


def _header_detection(grid: Grid, row: int, col: int) -> Any:
    for r1, c1, r2, c2 in grid.merged_ranges:
        if r1 <= row <= r2 and c1 <= col <= c2:
            if c2 - c1 + 1 > 3:
                if col != c1:
                    return None
                val = grid.cell_value(r1, c1)
                return val if _is_period_header_cell(val) else None
            return grid.cell_value(r1, c1)
    return grid.cell_value(row, col)


def _header_left(grid: Grid, row: int, col: int) -> Any:
    for current in range(col, 0, -1):
        value = _header_value(grid, row, current)
        if _ne(value):
            return value
    return None


def _column_up(grid: Grid, row: int, col: int) -> Any:
    for current in range(row, 0, -1):
        value = grid.cell_value(current, col)
        if _is_text(value) and not _period_like(value):
            return value
    return None


def _last_period_above(grid: Grid, row: int, col: int, min_row: int = 1) -> Any:
    for current in range(row, min_row - 1, -1):
        value = grid.cell_value(current, col)
        if _period_like(value) or parse_period(value) or MONTH_LABEL_RE.match(_clean_str(value)):
            return value
    return None


def _nearest_year_above(grid: Grid, row: int, col: int, min_row: int = 1) -> int | None:
    for current in range(row, min_row - 1, -1):
        value = grid.cell_value(current, col)
        if not _ne(value):
            continue
        match = YEAR_RE.search(str(value))
        if match:
            return int(match.group(1))
    return None


def _effective_bounds(grid: Grid, max_rows: int = 2000, max_cols: int = 700) -> tuple[int, int]:
    max_row = min(grid.max_row, max_rows)
    max_col = min(grid.max_col, max_cols)
    last_row = 0
    last_col = 0
    for r_idx, row in enumerate(grid._rows[:max_row], start=1):
        for c_idx, value in enumerate(row[:max_col], start=1):
            if _ne(value):
                last_row = max(last_row, r_idx)
                last_col = max(last_col, c_idx)
    return last_row, last_col


def _count_numeric(grid: Grid, row: int, col_start: int, col_end: int) -> int:
    return sum(
        1 for c in range(col_start, col_end + 1) if clean_number(grid.cell_value(row, c)) is not None
    )


def _count_text(grid: Grid, row: int, col_start: int, col_end: int) -> int:
    return sum(1 for c in range(col_start, col_end + 1) if _is_text(grid.cell_value(row, c)))


def _numeric_ratio(grid: Grid, col: int, row_start: int, row_end: int) -> tuple[int, int]:
    values = [grid.cell_value(r, col) for r in range(row_start, row_end + 1)]
    non_empty = [v for v in values if _ne(v)]
    numeric = sum(1 for v in non_empty if clean_number(v) is not None)
    return numeric, len(non_empty)


def _text_ratio(grid: Grid, col: int, row_start: int, row_end: int) -> tuple[int, int]:
    values = [grid.cell_value(r, col) for r in range(row_start, row_end + 1)]
    non_empty = [v for v in values if _ne(v)]
    text = sum(1 for v in non_empty if _is_text(v))
    return text, len(non_empty)


def _is_label_col(
    grid: Grid,
    col: int,
    row_start: int,
    row_end: int,
    header_rows: list[int] | None = None,
) -> bool:
    values = [grid.cell_value(r, col) for r in range(row_start, row_end + 1)]
    non_empty = [v for v in values if _ne(v)]
    if len(non_empty) < 2:
        return False
    # Excluir columnas auxiliares de marcas de nota al pie (ej. 'f', 'k', 'm', 'n', 'o' en IDH)
    # únicamente si carecen de encabezado propio o tienen encabezado de nota/llamada.
    footnote_marks = sum(1 for v in non_empty if FOOTNOTE_MARKER_RE.fullmatch(_clean_str(v)))
    if footnote_marks / len(non_empty) >= 0.8:
        scan_rows = header_rows if header_rows else list(range(max(1, row_start - 3), row_start))
        own_headers = [
            _clean_str(grid.cell_value(r, col))
            for r in scan_rows
            if _ne(grid.cell_value(r, col))
        ]
        if not own_headers or all(FOOTNOTE_HEADER_RE.match(h) for h in own_headers):
            return False
    labels = [v for v in non_empty if _is_label(v) and not _period_like(v)]
    return len(labels) / len(non_empty) >= 0.55


def _is_footnote_row(grid: Grid, row: int, cols: list[int]) -> bool:
    for col in cols:
        val = grid.cell_value(row, col)
        if _ne(val):
            text = _clean_str(val)
            if FOOTNOTE_ROW_RE.match(text):
                return True
    return False


def _trim_data_end(
    grid: Grid,
    data_start: int,
    last_data_row: int,
    label_cols: list[int],
    first_val_col: int,
    last_val_col: int,
) -> int:
    check_cols = label_cols or [1, 2]
    end = data_start
    for row in range(data_start, last_data_row + 1):
        if _is_footnote_row(grid, row, check_cols) and _count_numeric(
            grid, row, first_val_col, last_val_col
        ) == 0:
            break
        if not _is_footnote_row(grid, row, check_cols) and _count_numeric(
            grid, row, first_val_col, last_val_col
        ) >= 1:
            end = row
    return end


def _shift_data_start_after_header(
    grid: Grid,
    data_start: int,
    first_value_col: int,
    max_row: int,
    max_col: int,
) -> int:
    for row in range(data_start, min(data_start + 12, max_row) + 1):
        text = _count_text(grid, row, first_value_col, max_col)
        numeric = _count_numeric(grid, row, first_value_col, max_col)
        if text < 2 or text < numeric:
            continue
        end = row
        for nxt in range(row + 1, min(row + 4, max_row) + 1):
            nxt_text = _count_text(grid, nxt, first_value_col, max_col)
            nxt_numeric = _count_numeric(grid, nxt, first_value_col, max_col)
            if nxt_text >= 1 and nxt_text >= nxt_numeric:
                end = nxt
            else:
                break
        if any(
            _count_numeric(grid, nxt, first_value_col, max_col) >= 1
            for nxt in range(end + 1, min(end + 5, max_row) + 1)
        ):
            return end + 1
    return data_start


def _nearest_year(grid: Grid, rows: list[int], col: int, max_col: int) -> int | None:
    for distance in range(1, 14):
        for target in (col - distance, col + distance):
            if 1 <= target <= max_col:
                for row in rows:
                    value = _header_left(grid, row, target)
                    if value is None:
                        continue
                    exact = _fmt_date(value)
                    if exact:
                        return int(exact[:4])
                    match = YEAR_RE.search(str(value))
                    if match:
                        return int(match.group(1))
    return None


def _date_for_col(grid: Grid, rows: list[int], col: int, max_col: int) -> tuple[str | None, str]:
    raw_values: list[str] = []
    exact_dates: list[tuple[int, str]] = []
    last_row = rows[-1]
    for row in rows:
        value = _header_value(grid, row, col) if row == last_row else _header_left(grid, row, col)
        if _ne(value):
            exact = _fmt_date(value)
            if exact:
                exact_dates.append((row, exact))
                text = exact
            else:
                text = _clean_str(value)
            if text not in raw_values:
                raw_values.append(text)
    if exact_dates:
        last_val = _header_value(grid, last_row, col)
        last_is_leaf_month = (
            exact_dates[-1][0] != last_row
            and _ne(last_val)
            and _fmt_date(last_val) is None
            and MONTH_LABEL_RE.match(_clean_str(last_val).upper()) is not None
        )
        if not last_is_leaf_month:
            return exact_dates[-1][1], " | ".join(raw_values)
        yr = int(exact_dates[-1][1][:4])
        leaf_txt = _clean_str(last_val)
        parsed_leaf = parse_period(leaf_txt, default_year=yr)
        if parsed_leaf:
            return parsed_leaf, f"{yr} | {leaf_txt}"
    raw = " | ".join(raw_values)
    parsed = parse_period(raw)
    if parsed:
        return parsed, raw
    year = _nearest_year(grid, rows, col, max_col)
    parsed = parse_period(raw, default_year=year)
    if parsed:
        if year and raw and not YEAR_RE.search(raw):
            raw = f"{year} | {raw}"
        return parsed, raw
    for value in raw_values:
        parsed = parse_period(value, default_year=year)
        if parsed:
            return parsed, raw
    return None, raw


@dataclass
class Layout:
    mode: str
    max_row: int
    max_col: int
    data_start: int
    data_end: int
    data_start_col: int
    data_end_col: int
    date_rows: list[int] = field(default_factory=list)
    date_col: int | None = None
    year_col: int | None = None
    header_rows: list[int] = field(default_factory=list)
    label_cols: list[int] = field(default_factory=list)
    extra_attr_cols: list[int] = field(default_factory=list)
    unit_col: int | None = None
    constant_date: str | None = None
    is_month_year_matrix: bool = False


def _detect_month_year_matrix(grid: Grid, max_row: int, max_col: int) -> Layout | None:
    """Detecta matrices Mes (filas Enero..Diciembre) x Año (columnas 19xx/20xx)."""
    if max_row < 6 or max_col < 4:
        return None
    for row in range(1, min(max_row, 18) + 1):
        label_col = None
        for col in range(1, min(max_col, 5) + 1):
            val = _clean_str(grid.cell_value(row, col))
            if re.fullmatch(r"MES(?:ES)?", val, re.IGNORECASE):
                label_col = col
                break
        if label_col is None:
            for col in range(1, min(max_col, 4) + 1):
                months_below = sum(
                    1
                    for r in range(row + 1, min(max_row, row + 18) + 1)
                    if MONTH_LABEL_RE.match(_clean_str(grid.cell_value(r, col)))
                )
                if months_below >= 6:
                    label_col = col
                    break
        if label_col is None:
            continue

        year_cols = [
            c
            for c in range(label_col + 1, max_col + 1)
            if _is_pure_year(grid.cell_value(row, c)) is not None
        ]
        if len(year_cols) < 3:
            continue

        month_rows = [
            r
            for r in range(row + 1, min(max_row, row + 24) + 1)
            if MONTH_LABEL_RE.match(_clean_str(grid.cell_value(r, label_col)))
            and _count_numeric(grid, r, min(year_cols), max(year_cols)) >= 1
        ]
        if len(month_rows) < 6:
            continue

        return Layout(
            mode="wide",
            max_row=max_row,
            max_col=max_col,
            data_start=min(month_rows),
            data_end=max(month_rows),
            data_start_col=min(year_cols),
            data_end_col=max(year_cols),
            date_rows=[row],
            header_rows=[],
            label_cols=[label_col],
            is_month_year_matrix=True,
        )
    return None


def _is_date_header_row(grid: Grid, row: int, start_col: int, max_col: int) -> bool:
    """True si la fila parece encabezado de fechas/periodos (sin decimales ni etiquetas de fila)."""
    non_empty = [
        grid.cell_value(row, c)
        for c in range(start_col, max_col + 1)
        if _ne(grid.cell_value(row, c))
    ]
    if not non_empty:
        return False
    if any(isinstance(v, float) and not v.is_integer() for v in non_empty):
        return False
    valid = sum(1 for v in non_empty if _is_period_header_cell(v))
    return valid >= max(2, int(0.6 * len(non_empty)))


def _detect_wide(grid: Grid, max_row: int, max_col: int) -> Layout | None:
    candidates: list[tuple[int, int, list[int]]] = []
    for row in range(1, min(max_row, 45) + 1):
        date_cols = []
        distinct: set[str] = set()
        for col in range(1, max_col + 1):
            value = _header_detection(grid, row, col)
            if not _is_period_header_cell(value):
                continue
            parsed = _parse_period_for_detection(value)
            if parsed:
                date_cols.append(col)
                distinct.add(parsed)
        if (
            len(date_cols) >= 3
            and len(distinct) >= 3
            and _is_date_header_row(grid, row, min(date_cols), max_col)
        ):
            candidates.append((row, len(date_cols), date_cols))
    if not candidates:
        return None

    chosen, _, chosen_cols = max(candidates, key=lambda item: (item[1], -item[0]))
    first_cand_col = min(chosen_cols)
    date_rows = [chosen]
    while date_rows[0] > 1:
        previous = date_rows[0] - 1
        count = sum(
            1
            for c in range(first_cand_col, max_col + 1)
            if _is_period_header_cell(_header_detection(grid, previous, c))
        )
        if count >= 2 and _is_date_header_row(grid, previous, first_cand_col, max_col):
            date_rows.insert(0, previous)
        else:
            break
    while date_rows[-1] < min(max_row, 45):
        following = date_rows[-1] + 1
        has_row_label = any(
            _is_label(grid.cell_value(following, c)) and not DATE_HEADER_RE.match(_clean_str(grid.cell_value(following, c)))
            for c in range(1, first_cand_col)
        )
        if has_row_label:
            break
        count = sum(
            1
            for c in range(first_cand_col, max_col + 1)
            if _is_period_header_cell(_header_detection(grid, following, c))
        )
        if count >= 3 and _is_date_header_row(grid, following, first_cand_col, max_col):
            date_rows.append(following)
        else:
            break

    date_map = {c: _date_for_col(grid, date_rows, c, max_col) for c in range(1, max_col + 1)}
    valid_dates = [c for c, (iso, _) in date_map.items() if iso]
    if len(valid_dates) < 3:
        return None

    first_date_col = min(valid_dates)
    data_start = None
    threshold = max(1, int(0.12 * len(valid_dates)))
    for row in range(date_rows[-1] + 1, min(max_row, date_rows[-1] + 40) + 1):
        if _count_numeric(grid, row, first_date_col, max(valid_dates)) >= threshold:
            data_start = row
            break
    if not data_start:
        return None

    sample_end = min(max_row, data_start + 40)
    series_rows = [
        row
        for row in range(min(date_rows), data_start)
        if row not in date_rows
        and _count_text(grid, row, first_date_col, max_col) >= 1
        and _count_text(grid, row, first_date_col, max_col)
        >= _count_numeric(grid, row, first_date_col, max_col)
    ]

    label_cols = [
        col
        for col in range(1, first_date_col)
        if _is_label_col(grid, col, data_start, sample_end, header_rows=date_rows + series_rows)
    ]
    # Caso tablas como Edad (0, 1, 2...) o códigos a la izquierda de la primera fecha
    extra_attr_cols: list[int] = []
    unit_col: int | None = None
    for col in range(1, first_date_col):
        hdr = " ".join(
            _clean_str(_header_value(grid, r, col))
            for r in range(max(1, min(date_rows) - 1), data_start)
        ).upper()
        if re.search(r"\bUNIDAD(?:ES)?\b", hdr) and col in label_cols:
            unit_col = col
        elif ("CANTIDAD" in hdr or "CAEB" in hdr) and col not in label_cols:
            extra_attr_cols.append(col)
    if not label_cols:
        for col in range(1, first_date_col):
            if any(_ne(grid.cell_value(r, col)) for r in range(data_start, sample_end + 1)):
                label_cols.append(col)
                break

    first_data_col = first_date_col
    last_data_col = first_data_col
    for col in range(first_data_col, max_col + 1):
        numeric, _ = _numeric_ratio(grid, col, data_start, sample_end)
        if numeric >= 1 and date_map.get(col, (None, ""))[0]:
            last_data_col = col

    last_data_row = data_start
    for row in range(data_start, max_row + 1):
        if _count_numeric(grid, row, first_data_col, last_data_col) >= 1:
            last_data_row = row
    last_data_row = _trim_data_end(
        grid, data_start, last_data_row, label_cols, first_data_col, last_data_col
    )

    return Layout(
        mode="wide",
        max_row=max_row,
        max_col=max_col,
        data_start=data_start,
        data_end=last_data_row,
        data_start_col=first_data_col,
        data_end_col=last_data_col,
        date_rows=date_rows,
        header_rows=series_rows,
        label_cols=label_cols,
        extra_attr_cols=extra_attr_cols,
        unit_col=unit_col,
    )


def _detect_long(grid: Grid, max_row: int, max_col: int) -> Layout | None:
    candidates: list[tuple[int, int, int, bool, int]] = []
    scan_end = min(max_row, 90)
    for col in range(1, min(max_col, 10) + 1):
        count = 0
        best_specificity = 0
        keyword = False
        for row in range(4, scan_end + 1):
            value = grid.cell_value(row, col)
            if _is_period_header_cell(value):
                parsed = _parse_period_for_detection(value)
                if parsed:
                    count += 1
                    best_specificity = max(best_specificity, _specificity(value, parsed))
            if _ne(value) and len(_clean_str(value)) <= 30 and re.search(
                r"(SEM|MES|TRIM|FECHA|PERIODO|PERÍODO|AÑO|ANIO|GESTI)",
                str(value),
                re.IGNORECASE,
            ):
                keyword = True
        _, non_empty = _numeric_ratio(grid, col, 4, scan_end)
        text, _ = _text_ratio(grid, col, 4, scan_end)
        if count >= 3 and (count >= 0.25 * max(non_empty, 1) or keyword):
            candidates.append((best_specificity, count, col, keyword, text))
    if not candidates:
        return None

    candidates.sort(key=lambda item: (item[0], item[1], item[3], -item[2]), reverse=True)
    _, _, date_col, _, _ = candidates[0]

    year_col = None
    sample_dates = [
        grid.cell_value(row, date_col)
        for row in range(2, min(scan_end, 60) + 1)
        if _parse_period_for_detection(grid.cell_value(row, date_col))
    ]
    lacks_year = any(not YEAR_RE.search(str(v)) for v in sample_dates) if sample_dates else False
    if lacks_year:
        for _, _, candidate_col, _, _ in candidates[1:]:
            if candidate_col != date_col:
                values = [grid.cell_value(r, candidate_col) for r in range(2, min(scan_end, 60) + 1)]
                if sum(1 for v in values if YEAR_RE.search(str(v))) >= 3:
                    year_col = candidate_col
                    break

    excluded_date_cols = {date_col}
    if year_col:
        excluded_date_cols.add(year_col)
    for _, _, cand_col, kw, _ in candidates:
        if kw and any(
            DATE_HEADER_RE.match(_clean_str(grid.cell_value(r, cand_col)))
            for r in range(1, min(scan_end, 15) + 1)
        ):
            excluded_date_cols.add(cand_col)

    value_cols = []
    for col in range(1, max_col + 1):
        if col in excluded_date_cols:
            continue
        numeric, non_empty = _numeric_ratio(grid, col, 2, min(scan_end, 60))
        if numeric >= 2 and numeric >= 0.4 * max(non_empty, 1):
            value_cols.append(col)
    if not value_cols:
        return None
    first_value_col = min(value_cols)

    data_start = None
    for row in range(4, min(max_row, 100) + 1):
        if _count_numeric(grid, row, first_value_col, max_col) >= 1 and (
            _ne(grid.cell_value(row, date_col))
            or (year_col and _ne(grid.cell_value(row, year_col)))
        ):
            data_start = row
            break
    if not data_start:
        return None

    data_start = _shift_data_start_after_header(
        grid, data_start, first_value_col, max_row, max_col
    )

    header_rows = []
    for row in range(1, data_start):
        text = _count_text(grid, row, first_value_col, max_col)
        numeric = _count_numeric(grid, row, first_value_col, max_col)
        minimum = 3 if max_col > 12 else 1
        if text >= minimum and text >= numeric and not TITLE_META_RE.match(
            _clean_str(grid.cell_value(row, min(date_col, first_value_col)))
        ):
            header_rows.append(row)
    header_rows = header_rows[-4:]

    sample_end = min(max_row, data_start + 40)
    label_cols = [
        col
        for col in range(1, first_value_col)
        if col not in excluded_date_cols
        and _is_label_col(grid, col, data_start, sample_end, header_rows=header_rows)
    ]

    last_data_col = first_value_col
    for col in range(first_value_col, max_col + 1):
        if col in excluded_date_cols:
            continue
        numeric, _ = _numeric_ratio(grid, col, data_start, sample_end)
        if numeric >= 1:
            last_data_col = col

    last_data_row = data_start
    for row in range(data_start, max_row + 1):
        if _count_numeric(grid, row, first_value_col, last_data_col) >= 1:
            last_data_row = row
    last_data_row = _trim_data_end(
        grid, data_start, last_data_row, [date_col] + label_cols, first_value_col, last_data_col
    )

    return Layout(
        mode="long",
        max_row=max_row,
        max_col=max_col,
        data_start=data_start,
        data_end=last_data_row,
        data_start_col=first_value_col,
        data_end_col=last_data_col,
        date_col=date_col,
        year_col=year_col,
        header_rows=header_rows,
        label_cols=label_cols,
    )


def _detect_category(grid: Grid, max_row: int, max_col: int) -> Layout | None:
    constant = None
    best_specificity = 0
    for row in range(1, min(max_row, 12) + 1):
        for col in range(1, min(max_col, 12) + 1):
            raw = grid.cell_value(row, col)
            parsed = parse_period(raw)
            if parsed:
                specificity = _specificity(raw, parsed)
                if specificity > best_specificity:
                    best_specificity = specificity
                    constant = parsed

    header_row = None
    min_header_text = 3 if max_col >= 4 else 2
    for row in range(1, min(max_row, 30) + 1):
        text = _count_text(grid, row, 1, max_col)
        numeric = _count_numeric(grid, row, 1, max_col)
        if text >= min_header_text and text >= numeric:
            header_row = row
            break
    if not header_row:
        return None

    header_rows = [header_row]
    if header_row > 1:
        prev = header_row - 1
        has_super_merge = any(
            r1 == prev and c2 - c1 + 1 >= 3 and _is_label(grid.cell_value(r1, c1))
            for r1, c1, _, c2 in grid.merged_ranges
        )
        if has_super_merge and not TITLE_META_RE.match(_clean_str(grid.cell_value(prev, 1))):
            header_rows.insert(0, prev)

    for row in range(header_row + 1, min(max_row, header_row + 6) + 1):
        text = _count_text(grid, row, 1, max_col)
        numeric = _count_numeric(grid, row, 1, max_col)
        if numeric >= 3 or (numeric >= 1 and _count_text(grid, row, 1, min(max_col, 4)) >= 1):
            break
        if text >= 1:
            header_rows.append(row)
        elif text == 0:
            break

    data_start = None
    min_row_nums = 3 if max_col >= 5 else 1
    for row in range(header_rows[-1] + 1, min(max_row, header_rows[-1] + 25) + 1):
        if _count_numeric(grid, row, 1, max_col) >= min_row_nums:
            data_start = row
            break
    if not data_start:
        return None

    sample_end = min(max_row, data_start + 40)
    early_end = min(max_row, data_start + 15)

    # Identifica columnas que son cabeceras de texto o etiquetas en todo el ancho (soporta MIP)
    label_cols = [
        col
        for col in range(1, max_col + 1)
        if _is_label_col(grid, col, data_start, sample_end, header_rows=header_rows)
        or (col == 1 and _count_text(grid, col, data_start, sample_end) >= 2)
    ]
    # Si col 1 está combinada con col 2 en el encabezado (ej. IDH ranking + país), col 1 es etiqueta
    for r1, c1, r2, c2 in grid.merged_ranges:
        if r1 in header_rows and c1 == 1 and c2 > 1:
            for col in range(1, c2 + 1):
                if col not in label_cols:
                    label_cols.append(col)
    label_cols.sort()

    first_data_col = None
    for col in range(1, max_col + 1):
        if col in label_cols:
            continue
        numeric, _ = _numeric_ratio(grid, col, data_start, early_end)
        if numeric >= 2:
            first_data_col = col
            break
    if not first_data_col:
        for col in range(1, max_col + 1):
            if col not in label_cols and _numeric_ratio(grid, col, data_start, sample_end)[0] >= 1:
                first_data_col = col
                break
    if not first_data_col:
        return None

    last_data_col = first_data_col
    for col in range(first_data_col, max_col + 1):
        if col in label_cols:
            continue
        numeric, _ = _numeric_ratio(grid, col, data_start, sample_end)
        if numeric >= 1:
            last_data_col = col

    last_data_row = data_start
    for row in range(data_start, max_row + 1):
        if _count_numeric(grid, row, first_data_col, last_data_col) >= 1:
            last_data_row = row
    last_data_row = _trim_data_end(
        grid, data_start, last_data_row, label_cols, first_data_col, last_data_col
    )

    return Layout(
        mode="category",
        max_row=max_row,
        max_col=max_col,
        data_start=data_start,
        data_end=last_data_row,
        data_start_col=first_data_col,
        data_end_col=last_data_col,
        header_rows=header_rows,
        label_cols=label_cols,
        constant_date=constant,
    )


def detect_layout(grid: Grid) -> Layout | None:
    """Detecta la disposición de la hoja: matriz Mes×Año, wide, long o category."""
    max_row, max_col = _effective_bounds(grid)
    if max_row < 4 or max_col < 2:
        return None
    matrix = _detect_month_year_matrix(grid, max_row, max_col)
    if matrix:
        return matrix
    wide = _detect_wide(grid, max_row, max_col)
    if wide and wide.date_rows and wide.data_end_col - wide.data_start_col >= 10:
        return wide
    for detector in (_detect_long, _detect_wide, _detect_category):
        layout = detector(grid, max_row, max_col)
        if layout:
            return layout
    return None


def _detect_unit(grid: Grid, max_col: int, max_row_scan: int = 14) -> str:
    pattern = re.compile(
        r"\(([^)]*(?:En\s+|Porcentaje|Millones|Miles|Bs\.?|USD|Dólares|Dolares|"
        r"Índice|Indice|Base\s+|Año\s+de\s+referencia|Peso\s+neto|Días|Toneladas|"
        r"Kilómetros|Metros|Grados|Cabec?as|Unidades|\d{4}\s*=\s*100)[^)]*)\)",
        re.IGNORECASE,
    )
    plain_pattern = re.compile(
        r"^(?:Expresado\s+en|Año\s+de\s+referencia|"
        r"En\s+(?:bolivianos|d[oó]lares|miles|millones|porcentaje|toneladas|unidades)\b|"
        r"Base\s+[^\n]{3,40}=\s*100)",
        re.IGNORECASE,
    )
    for row in range(1, min(grid.max_row, max_row_scan) + 1):
        for col in range(1, min(max_col, 8) + 1):
            value = grid.cell_value(row, col)
            if not _ne(value):
                continue
            text = _clean_str(value)
            match = pattern.search(text)
            if match:
                return match.group(1).strip()
            if plain_pattern.match(text):
                return text
    return ""


def _currency_from_unit(sheet_unit: str) -> str:
    """Devuelve moneda canónica si la unidad de la hoja declara Bolivianos o Dólares."""
    if not sheet_unit:
        return ""
    if re.search(r"(?<!\w)(?:bolivianos?|bs\.?)(?!\w)", sheet_unit, re.IGNORECASE):
        return "Bolivianos"
    if re.search(r"(?<!\w)(?:d[oó]lares|usd|us\$|\$us)(?!\w)", sheet_unit, re.IGNORECASE):
        return "Dólares"
    return ""


def _combine_currency_unit(pkg_unit: str, sheet_unit: str) -> str:
    """Conserva moneda (y escala si aplica) junto a la unidad de empaque en cuadros de precios."""
    if not pkg_unit:
        return sheet_unit
    if NON_PRICE_UNIT_RE.search(pkg_unit) or "%" in pkg_unit:
        return pkg_unit
    currency = _currency_from_unit(sheet_unit)
    if currency and not _currency_from_unit(pkg_unit):
        scale_match = SCALE_PREFIX_RE.search(sheet_unit)
        if scale_match:
            scale = scale_match.group(1).capitalize()
            return f"{scale} {currency.lower()} / {pkg_unit}"
        return f"{currency} / {pkg_unit}"
    return pkg_unit


def _extract_table_context(
    grid: Grid,
    layout: Layout,
    archivo: str,
    hoja: str,
    num_sheets: int,
) -> str:
    """Extrae un título conciso y único por hoja para evitar colisiones entre cuadros."""
    limit_row = min(
        [layout.data_start] + layout.date_rows + layout.header_rows
    )
    title = ""
    for row in range(1, max(2, limit_row)):
        for col in range(1, min(layout.max_col, 8) + 1):
            val = grid.cell_value(row, col)
            if not _ne(val):
                continue
            text = _clean_str(val)
            if (
                len(text) < 8
                or clean_number(text) is not None
                or TITLE_META_RE.match(text)
                or DATE_HEADER_RE.match(text)
            ):
                continue
            title = text
            break
        if title:
            break

    if not title:
        title = Path(archivo).stem

    if num_sheets > 1 and hoja:
        hoja_clean = _clean_str(hoja)
        hoja_slug = to_slug(hoja_clean)
        title_slug = to_slug(title)
        if hoja_slug and hoja_slug not in title_slug and not re.fullmatch(r"HOJA\d*", hoja_slug):
            return f"{title} [{hoja_clean}]"
    return title


def _row_hierarchy_key(
    grid: Grid,
    row: int,
    label_cols: list[int],
    row_styles: dict[tuple[int, int], tuple[bool, float]],
    has_bold_contrast: bool,
    has_data: bool,
) -> tuple[int, float]:
    """Calcula nivel jerárquico (tier, indent) de una fila de etiqueta."""
    primary_col = label_cols[0]
    raw_val = grid.cell_value(row, primary_col)
    text = _clean_str(raw_val)
    raw_str = str(raw_val or "")
    lead_spaces = len(raw_str) - len(raw_str.lstrip(" "))
    bold, indent = row_styles.get((row, primary_col), (False, 0.0))
    eff_indent = round(indent * 2.0 + lead_spaces / 2.0, 2)

    if not has_data:
        is_caps = text == text.upper() and any(ch.isalpha() for ch in text)
        return (0 if (is_caps or bold) else 1, eff_indent)
    if has_bold_contrast and bold:
        return (2, 0.0)
    return (3, eff_indent)


def _build_row_paths(
    grid: Grid,
    layout: Layout,
    row_styles: dict[tuple[int, int], tuple[bool, float]],
) -> dict[int, str]:
    """Construye la ruta jerárquica completa para cada fila de datos."""
    if not layout.label_cols:
        return {}

    primary_col = layout.label_cols[0]
    has_bold_vals = [
        row_styles.get((r, primary_col), (False, 0.0))[0]
        for r in range(layout.data_start, layout.data_end + 1)
        if _ne(grid.cell_value(r, primary_col))
        and _count_numeric(grid, r, layout.data_start_col, layout.data_end_col) >= 1
    ]
    has_bold_contrast = any(has_bold_vals) and not all(has_bold_vals)

    # Si hay varias filas arriba del data_start sin datos (cabecera de sección inicial), empezar ahí
    scan_start = layout.data_start
    header_floor = max(layout.date_rows + layout.header_rows, default=0)
    while scan_start - 1 > header_floor and scan_start - 1 >= 1:
        prev = scan_start - 1
        if (
            _ne(grid.cell_value(prev, primary_col))
            and _count_numeric(grid, prev, layout.data_start_col, layout.data_end_col) == 0
            and not _is_footnote_row(grid, prev, layout.label_cols)
        ):
            scan_start = prev
        else:
            break

    stack: list[tuple[tuple[int, float], str, bool]] = []
    paths: dict[int, str] = {}
    for row in range(scan_start, layout.data_end + 1):
        # Recupera columnas de etiqueta propagadas (ej. col 1 combinada verticalmente en CEC 2014)
        row_vals: list[str] = []
        for col in layout.label_cols:
            val = _header_value(grid, row, col)
            if not _ne(val):
                continue
            txt = _clean_str(val)
            if (
                col == 1
                and len(layout.label_cols) >= 2
                and re.fullmatch(r"\d{1,3}", txt)
                and _ne(grid.cell_value(row, layout.label_cols[1]))
            ):
                # Ranking numérico en cuadros como IDH cuando col 2 ya tiene el país
                continue
            if txt not in row_vals:
                row_vals.append(txt)

        if not row_vals:
            continue
        joined_row = " | ".join(row_vals)
        if FOOTNOTE_ROW_RE.match(joined_row) or DATE_HEADER_RE.match(joined_row):
            continue

        numeric_count = _count_numeric(grid, row, layout.data_start_col, layout.data_end_col)
        has_data = numeric_count >= 1
        key = _row_hierarchy_key(
            grid, row, layout.label_cols, row_styles, has_bold_contrast, has_data
        )

        # Cabeceras de sección con año (ej. actos electorales '2013 - ...' vs '2014 - ...')
        # son siempre hermanas entre sí independientemente de pequeñas variaciones de sangría
        if not has_data and YEAR_SECTION_RE.match(joined_row):
            for idx in range(len(stack) - 1, -1, -1):
                if not stack[idx][2] and YEAR_SECTION_RE.match(stack[idx][1]):
                    del stack[idx:]
                    break

        # Evitar que una fila TOTAL de nivel plano absorba filas hermanas sin sangría o en MAYÚSCULAS
        while stack and stack[-1][0] >= key:
            stack.pop()
        if (
            stack
            and stack[-1][2]
            and re.match(r"^TOTAL\b", stack[-1][1], re.IGNORECASE)
            and has_data
            and key[1] == 0.0
            and (joined_row == joined_row.upper() or row_vals[0] == row_vals[0].upper())
        ):
            stack.pop()

        full_parts = [item[1] for item in stack] + [joined_row]
        # Añadir atributos extra (ej. CANTIDAD o código CAEB) si existen en la fila
        for attr_col in layout.extra_attr_cols:
            attr_val = grid.cell_value(row, attr_col)
            if _ne(attr_val):
                attr_txt = _clean_str(attr_val)
                if attr_txt not in full_parts:
                    full_parts.append(attr_txt)

        if has_data:
            paths[row] = " | ".join(full_parts)

        # Solo las filas de sección o totales en negrita actúan como ancestros en la pila
        if not has_data or (has_bold_contrast and key[0] == 2) or (
            key[0] == 3 and key[1] == 0.0 and not stack
        ):
            # Si es fila con datos normal (no negrita ni sin datos), solo empujar si es nivel superior
            if not has_data or (has_bold_contrast and key[0] == 2):
                stack.append((key, joined_row, has_data))
            elif key[0] == 3:
                # Si la fila siguiente tiene mayor indentación, esta fila es padre potencial
                next_row = row + 1
                if next_row <= layout.data_end:
                    next_raw = str(grid.cell_value(next_row, primary_col) or "")
                    next_lead = len(next_raw) - len(next_raw.lstrip(" "))
                    _, next_ind = row_styles.get((next_row, primary_col), (False, 0.0))
                    if round(next_ind * 2.0 + next_lead / 2.0, 2) > key[1]:
                        stack.append((key, joined_row, has_data))

    return paths


def _col_header_parts(grid: Grid, header_rows: list[int], col: int) -> list[str]:
    """Resuelve los encabezados verticales de columna respetando rangos combinados."""
    if not header_rows:
        return []
    parts: list[str] = []
    last_row = header_rows[-1]
    has_merges = bool(grid.merged_ranges)
    last_non_empty = sum(
        1 for c in range(1, grid.max_col + 1) if _ne(grid.cell_value(last_row, c))
    )

    for row in header_rows:
        value = _header_value(grid, row, col)
        if not _ne(value) and row < last_row and not has_merges:
            row_non_empty = sum(
                1 for c in range(1, grid.max_col + 1) if _ne(grid.cell_value(row, c))
            )
            if 0 < row_non_empty < last_non_empty:
                value = _header_left(grid, row, col)
        if _is_label(value):
            text = _clean_str(value)
            if (
                text not in parts
                and not _is_period_header_cell(text)
                and not DATE_HEADER_RE.match(text)
            ):
                parts.append(text)
    return parts


def _is_form_sheet(grid: Grid, max_col: int) -> bool:
    numeric = 0
    has_form_marker = False
    for row in range(1, min(grid.max_row, 80) + 1):
        text = " ".join(
            str(grid.cell_value(row, c))
            for c in range(1, min(max_col, 10) + 1)
            if _ne(grid.cell_value(row, c))
        )
        if FORM_WORDS.search(text):
            has_form_marker = True
        numeric += _count_numeric(grid, row, 1, max_col)
    if numeric < 3:
        return True
    return has_form_marker and numeric < 25


def _is_sub_annual_period(value: Any) -> bool:
    return _ne(value) and _is_pure_year(value) is None and _period_like(value)


def _long_year_overrides(
    grid: Grid, col: int, row_start: int, row_end: int
) -> dict[int, int]:
    """Corrige erratas de bloque de año duplicado consecutivo en cabeceras de bloque sub-anual."""
    markers: list[tuple[int, int]] = []
    for r in range(row_start, row_end + 1):
        yr = _is_pure_year(grid.cell_value(r, col))
        if yr is not None:
            markers.append((r, yr))
    if len(markers) < 3:
        return {}
    # No aplicar en tablas con filas anuales repetidas adyacentes (ej. 2018, 2018, 2020, 2020)
    if any(
        markers[i + 1][0] == markers[i][0] + 1 and markers[i + 1][1] == markers[i][1]
        for i in range(len(markers) - 1)
    ):
        return {}
    overrides: dict[int, int] = {}
    for idx in range(1, len(markers) - 1):
        prev_row, prev_raw_yr = markers[idx - 1]
        prev_yr = overrides.get(prev_row, prev_raw_yr)
        cur_row, cur_yr = markers[idx]
        next_row, next_yr = markers[idx + 1]
        if (
            cur_yr == next_yr
            and cur_yr - prev_yr == 2
            and cur_row - prev_row >= 2
            and next_row - cur_row >= 2
            and any(
                _is_sub_annual_period(grid.cell_value(r, col))
                for r in range(prev_row + 1, cur_row)
            )
            and any(
                _is_sub_annual_period(grid.cell_value(r, col))
                for r in range(cur_row + 1, next_row)
            )
        ):
            overrides[cur_row] = cur_yr - 1
    return overrides


def _nearest_year_above_with_overrides(
    grid: Grid,
    row: int,
    col: int,
    min_row: int,
    overrides: dict[int, int],
) -> int | None:
    for current in range(row, min_row - 1, -1):
        if current in overrides:
            return overrides[current]
        value = grid.cell_value(current, col)
        if not _ne(value):
            continue
        exact = _fmt_date(value)
        if exact:
            return int(exact[:4])
        match = YEAR_RE.search(str(value))
        if match:
            return int(match.group(1))
    return None


def extract_sheet(
    grid: Grid,
    row_styles: dict[tuple[int, int], tuple[bool, float]],
    familia: str,
    archivo: str,
    hoja: str,
    publicacion: str,
    num_sheets: int = 1,
    min_valores: int = 3,
) -> tuple[pd.DataFrame | None, str]:
    """Detecta el layout de la hoja y la aplana al esquema tidy estándar."""
    layout = detect_layout(grid)
    if not layout:
        return None, "sin_layout"
    if _is_form_sheet(grid, layout.max_col):
        return None, "formulario"

    table_context = _extract_table_context(grid, layout, archivo, hoja, num_sheets)
    flattener = TableFlattener(f"{familia}:{archivo}:{hoja}").from_grid(grid)
    flattener.data_bounds(
        layout.data_start,
        layout.data_start_col,
        layout.data_end,
        layout.data_end_col,
    )

    if layout.label_cols:
        label_col_set = set(layout.label_cols)
        flattener.filter(lambda ctx: ctx.col not in label_col_set)

    # Filtrar filas de notas al pie que puedan haber quedado dentro del rango
    check_note_cols = layout.label_cols or ([layout.date_col] if layout.date_col else [1])
    flattener.filter(lambda ctx: not _is_footnote_row(grid, ctx.row, check_note_cols))

    row_paths = _build_row_paths(grid, layout, row_styles)

    if layout.is_month_year_matrix:
        year_by_col = {
            c: _is_pure_year(grid.cell_value(layout.date_rows[0], c))
            for c in range(layout.data_start_col, layout.data_end_col + 1)
        }
        label_col = layout.label_cols[0]

        def fecha_matrix(ctx: Any) -> str:
            y = year_by_col.get(ctx.col)
            m_raw = _clean_str(grid.cell_value(ctx.row, label_col))
            mes = _month_from_token(re.sub(r"\(\d+\)", "", m_raw))
            if y and mes:
                return f"{y:04d}-{mes:02d}-01"
            return publicacion or f"F{ctx.row}"

        def periodo_matrix(ctx: Any) -> str:
            y = year_by_col.get(ctx.col)
            m_raw = _clean_str(grid.cell_value(ctx.row, label_col))
            return f"{y}-{m_raw}" if y else m_raw

        flattener.filter(
            lambda ctx: year_by_col.get(ctx.col) is not None
            and _month_from_token(re.sub(r"\(\d+\)", "", _clean_str(grid.cell_value(ctx.row, label_col))))
            is not None
        )
        flattener.bind("fecha", fecha_matrix)
        flattener.bind("periodo", periodo_matrix)

        def serie_fn(ctx: Any) -> str:
            return table_context

    elif layout.mode == "wide":
        date_map = {
            col: _date_for_col(grid, layout.date_rows, col, layout.max_col)
            for col in range(layout.data_start_col, layout.data_end_col + 1)
        }
        fallback = publicacion or layout.constant_date or ""
        flattener.filter(lambda ctx: date_map.get(ctx.col, (None, ""))[0] is not None)

        def fecha_wide(ctx: Any) -> str:
            parsed, raw = date_map.get(ctx.col, (None, ""))
            return parsed or fallback or raw or f"F{ctx.row}"

        def periodo_wide(ctx: Any) -> str:
            parsed, raw = date_map.get(ctx.col, (None, ""))
            return raw or parsed or fallback

        flattener.bind("fecha", fecha_wide)
        flattener.bind("periodo", periodo_wide)

        def serie_fn(ctx: Any) -> str:
            parts = [table_context]
            col_parts = _col_header_parts(grid, layout.header_rows, ctx.col)
            for cp in col_parts:
                if cp not in parts:
                    parts.append(cp)
            r_path = row_paths.get(ctx.row, "")
            if r_path:
                for rp in r_path.split(" | "):
                    if rp and rp not in parts:
                        parts.append(rp)
            elif not col_parts:
                parts.append(f"COL_{ctx.col}")
            return " | ".join(parts)

    elif layout.mode == "long":
        assert layout.date_col is not None
        date_col = layout.date_col
        year_floor = min(
            layout.data_start,
            max(layout.header_rows, default=0) + 1,
        )
        has_sub_annual = any(
            _is_sub_annual_period(grid.cell_value(r, date_col))
            for r in range(layout.data_start, layout.data_end + 1)
        )
        year_overrides = (
            _long_year_overrides(grid, date_col, year_floor, layout.data_end)
            if has_sub_annual and layout.year_col is None
            else {}
        )
        date_cache: dict[int, tuple[str | None, str, bool]] = {}

        def _resolve_long_row(row: int) -> tuple[str | None, str, bool]:
            if row in date_cache:
                return date_cache[row]
            cell_date = grid.cell_value(row, date_col)
            if layout.year_col:
                cell_year = grid.cell_value(row, layout.year_col)
                if _ne(cell_year) and not _ne(cell_date):
                    yr = year_overrides.get(row, _is_pure_year(cell_year))
                    parsed = f"{yr:04d}-01-01" if yr else parse_period(cell_year)
                    res = (parsed, str(yr) if yr else _clean_str(cell_year), True)
                    date_cache[row] = res
                    return res
                yr_above = _nearest_year_above_with_overrides(
                    grid, row, layout.year_col, year_floor, year_overrides
                )
                # No cruzar un cambio de año hacia arriba para buscar el mes
                stop_row = layout.data_start
                for r_up in range(row, layout.data_start - 1, -1):
                    if _ne(grid.cell_value(r_up, layout.year_col)):
                        stop_row = r_up
                        break
                raw_val = _last_period_above(grid, row, date_col, stop_row)
                parsed = parse_period(raw_val, default_year=yr_above)
                raw_txt = f"{yr_above} | {_clean_str(raw_val)}" if (yr_above and _ne(raw_val) and not YEAR_RE.search(str(raw_val))) else _clean_str(raw_val)
                if parsed is None and yr_above:
                    parsed = f"{yr_above:04d}-01-01"
                    raw_txt = str(yr_above)
                res = (parsed, raw_txt, False)
                date_cache[row] = res
                return res

            # Sin year_col: buscar año en date_col hacia arriba (incluyendo filas entre header y data_start)
            pure_yr = year_overrides.get(row, _is_pure_year(cell_date))
            if pure_yr is not None:
                res = (f"{pure_yr:04d}-01-01", str(pure_yr), has_sub_annual)
                date_cache[row] = res
                return res

            raw_val = _last_period_above(grid, row, date_col, layout.data_start)
            yr_above = _nearest_year_above_with_overrides(
                grid, row, date_col, year_floor, year_overrides
            )
            parsed = parse_period(raw_val, default_year=yr_above)
            raw_txt = _clean_str(raw_val)
            if yr_above and raw_txt and not YEAR_RE.search(raw_txt):
                raw_txt = f"{yr_above} | {raw_txt}"
            if parsed is None and yr_above:
                parsed = f"{yr_above:04d}-01-01"
                raw_txt = str(yr_above)
            res = (parsed, raw_txt, False)
            date_cache[row] = res
            return res

        def fecha_long(ctx: Any) -> str:
            parsed, raw, _ = _resolve_long_row(ctx.row)
            return parsed or publicacion or raw or f"F{ctx.row}"

        def periodo_long(ctx: Any) -> str:
            parsed, raw, _ = _resolve_long_row(ctx.row)
            return raw or parsed or publicacion

        flattener.bind("fecha", fecha_long)
        flattener.bind("periodo", periodo_long)

        def serie_fn(ctx: Any) -> str:
            parts = [table_context]
            col_parts = _col_header_parts(grid, layout.header_rows, ctx.col)
            if not col_parts:
                header = _column_up(grid, ctx.row - 1, ctx.col)
                if _is_text(header) and not _period_like(header) and not DATE_HEADER_RE.match(_clean_str(header)):
                    col_parts = [_clean_str(header)]
            for cp in col_parts:
                if cp not in parts:
                    parts.append(cp)
            r_path = row_paths.get(ctx.row, "")
            if r_path:
                for rp in r_path.split(" | "):
                    if rp and rp not in parts:
                        parts.append(rp)
            cell_dc = grid.cell_value(ctx.row, date_col)
            if _is_label(cell_dc):
                dc_clean = _clean_str(cell_dc)
                if not _period_like(cell_dc):
                    if dc_clean not in parts:
                        parts.append(dc_clean)
                elif YEAR_RE.search(dc_clean):
                    # Ej. "BOLIVIA 1989" o "ENNA 2016": conservar etiqueta geográfica/encuesta sin el año
                    stripped = re.sub(r"\s*[-–]?\s*(19\d{2}|20\d{2})\b.*", "", dc_clean).strip(" -–:")
                    if (
                        len(stripped) >= 3
                        and not _period_like(stripped)
                        and not DATE_HEADER_RE.match(stripped)
                        and stripped not in parts
                    ):
                        parts.append(stripped)
            _, _, is_annual = _resolve_long_row(ctx.row)
            if is_annual:
                parts.append("Anual")
            return " | ".join(parts)

    else:
        constant = layout.constant_date or publicacion or ""
        col_dates = {}
        for c in range(layout.data_start_col, layout.data_end_col + 1):
            raw_hdr = " ".join(
                _clean_str(_header_value(grid, r, c))
                for r in layout.header_rows
                if _ne(_header_value(grid, r, c))
            )
            col_dates[c] = parse_period(raw_hdr) if _is_period_header_cell(raw_hdr) else None

        # Si los encabezados de sección por fila contienen años distintos (ej. 3010301, 3080601),
        # usar el año del ancestro como fecha de la fila y normalizar el nombre de serie.
        row_section_years: dict[int, str] = {}
        row_section_clean: dict[int, str] = {}
        distinct_anc_years: set[str] = set()
        for r, r_path in row_paths.items():
            ancestors = r_path.split(" | ")[:-1]
            found_yr = ""
            cleaned_ancestors: list[str] = []
            for anc in ancestors:
                m_anc = YEAR_RE.search(anc)
                if m_anc and (_is_period_header_cell(anc) or re.search(r"\b(?:BOLIVIA|ENNA)\s+(19\d{2}|20\d{2})\b", anc, re.IGNORECASE)):
                    found_yr = f"{int(m_anc.group(1)):04d}-01-01"
                    stripped = re.sub(r"\s*[-–]?\s*(19\d{2}|20\d{2})\b", "", anc).strip(" -–:")
                    if stripped:
                        cleaned_ancestors.append(stripped)
                else:
                    cleaned_ancestors.append(anc)
            if found_yr:
                distinct_anc_years.add(found_yr)
                row_section_years[r] = found_yr
                leaf = r_path.split(" | ")[-1]
                row_section_clean[r] = " | ".join(cleaned_ancestors + [leaf])
        use_row_section_years = len(distinct_anc_years) >= 2

        def fecha_cat(ctx: Any) -> str:
            if col_dates.get(ctx.col):
                return str(col_dates[ctx.col])
            if use_row_section_years and ctx.row in row_section_years:
                return row_section_years[ctx.row]
            return constant or f"P{layout.data_start}"

        def periodo_cat(ctx: Any) -> str:
            return fecha_cat(ctx)

        flattener.bind("fecha", fecha_cat)
        flattener.bind("periodo", periodo_cat)

        def serie_fn(ctx: Any) -> str:
            parts = [table_context]
            col_parts = _col_header_parts(grid, layout.header_rows, ctx.col)
            for cp in col_parts:
                if cp not in parts:
                    parts.append(cp)
            r_path = (
                row_section_clean.get(ctx.row, row_paths.get(ctx.row, ""))
                if use_row_section_years
                else row_paths.get(ctx.row, "")
            )
            if r_path:
                for rp in r_path.split(" | "):
                    if rp and rp not in parts:
                        parts.append(rp)
            elif not col_parts:
                parts.append(f"COL_{ctx.col}")
            return " | ".join(parts)

    flattener.bind("serie", serie_fn)

    def serie_id(ctx: Any) -> str:
        serie = serie_fn(ctx).strip()
        if not serie:
            return ""
        return f"{to_slug(familia)}__{to_slug(serie)}"

    flattener.bind("serie_id", serie_id)
    flattener.primary_key("serie_id", "fecha")
    flattener.on_duplicate("keep_last")

    try:
        frame = flattener.to_dataframe(include_coords=True)
    except Exception as exc:  # noqa: BLE001
        return None, f"error:{type(exc).__name__}:{exc}"

    if frame.empty:
        return None, "sin_datos"

    frame = frame.rename(columns={"_row": "fila", "_col": "columna"})
    sheet_unit = _detect_unit(grid, layout.max_col) or DEFAULT_UNITS.get(familia, "")
    if BASE_INDEX_UNIT_RE.match(sheet_unit) and (
        VARIATION_SHEET_RE.search(hoja) or VARIATION_SHEET_RE.search(table_context)
    ):
        sheet_unit = "Porcentaje"
    if layout.unit_col is not None:
        unit_col = layout.unit_col
        frame["unidad"] = [
            _combine_currency_unit(_clean_str(grid.cell_value(int(r), unit_col)), sheet_unit)
            for r in frame["fila"]
        ]
    else:
        frame["unidad"] = sheet_unit

    frame["familia"] = familia
    frame["archivo"] = archivo
    frame["hoja"] = hoja
    frame["publicacion"] = publicacion
    frame["metodo"] = layout.mode
    frame["serie"] = frame["serie"].fillna("").astype(str).str.strip()
    frame["periodo"] = frame["periodo"].fillna("").astype(str).str.strip()
    frame["fecha"] = frame["fecha"].fillna("").astype(str).str.strip()
    frame["serie_id"] = frame["serie_id"].fillna("").astype(str).str.strip()
    frame["valor"] = pd.to_numeric(frame["valor"], errors="coerce")

    frame = frame[frame["serie_id"] != ""]
    frame = frame[frame["serie"] != ""]
    frame = frame[
        ~frame["serie"].str.contains(r"(?:al trimestre|eje derecho)", case=False, regex=True)
    ]
    frame = frame[frame["valor"].notna()]

    if len(frame) < min_valores:
        return None, "muy_pocos_valores"
    return frame[OUTPUT_COLUMNS].copy(), "ok"


def _load_xls_grids(
    file_path: Path,
) -> dict[str, tuple[Grid, dict[tuple[int, int], tuple[bool, float]]]]:
    """Carga libros .xls heredados de forma nativa vía xlrd preservando fechas, merges y estilos."""
    import xlrd

    wb = xlrd.open_workbook(file_path, formatting_info=True)
    loaded: dict[str, tuple[Grid, dict[tuple[int, int], tuple[bool, float]]]] = {}
    for name in wb.sheet_names():
        ws = wb.sheet_by_name(name)
        max_r = min(ws.nrows, 2000)
        max_c = min(ws.ncols, 700)
        rows: list[tuple[Any, ...]] = []
        styles: dict[tuple[int, int], tuple[bool, float]] = {}
        style_cols = min(max_c, 25)
        for r in range(max_r):
            row_vals: list[Any] = []
            for c in range(max_c):
                cell = ws.cell(r, c)
                ctype = cell.ctype
                val: Any
                if ctype in (xlrd.XL_CELL_EMPTY, xlrd.XL_CELL_BLANK, xlrd.XL_CELL_ERROR):
                    val = None
                elif ctype == xlrd.XL_CELL_DATE:
                    try:
                        val = xlrd.xldate_as_datetime(cell.value, wb.datemode)
                    except (ValueError, OverflowError):
                        val = cell.value
                elif ctype == xlrd.XL_CELL_BOOLEAN:
                    val = bool(cell.value)
                elif ctype == xlrd.XL_CELL_NUMBER:
                    fval = float(cell.value)
                    val = int(fval) if math.isfinite(fval) and fval.is_integer() else fval
                else:
                    val = cell.value
                row_vals.append(val)
                if c < style_cols and val is not None and cell.xf_index is not None:
                    xf = wb.xf_list[cell.xf_index]
                    font = wb.font_list[xf.font_index]
                    bold = bool(font.bold or font.weight >= 700)
                    indent = float(xf.alignment.indent_level or 0.0)
                    if bold or indent:
                        styles[(r + 1, c + 1)] = (bold, indent)
            rows.append(tuple(row_vals))
        merged = [
            (rlo + 1, clo + 1, rhi, chi)
            for (rlo, rhi, clo, chi) in getattr(ws, "merged_cells", [])
        ]
        loaded[name] = (Grid(rows, sheet_name=name, merged_ranges=merged), styles)
    return loaded


def load_workbook_grids(
    file_path: Path,
) -> dict[str, tuple[Grid, dict[tuple[int, int], tuple[bool, float]]]]:
    """Carga hojas de un libro Excel (.xlsx/.xlsm/.xls) preservando rangos combinados y estilos."""
    if file_path.suffix.lower() == ".xls":
        return _load_xls_grids(file_path)
    wb = openpyxl.load_workbook(file_path, data_only=True, read_only=False)
    try:
        loaded: dict[str, tuple[Grid, dict[tuple[int, int], tuple[bool, float]]]] = {}
        for name in wb.sheetnames:
            ws = wb[name]
            if not hasattr(ws, "iter_rows"):
                continue
            max_r = min(ws.max_row or 0, 2000)
            max_c = min(ws.max_column or 0, 700)
            rows = [
                tuple(row[:max_c])
                for row in ws.iter_rows(min_row=1, max_row=max_r, values_only=True)
            ]
            merged = [
                (rng.min_row, rng.min_col, rng.max_row, rng.max_col)
                for rng in getattr(getattr(ws, "merged_cells", None), "ranges", [])
            ]
            grid = Grid(rows, sheet_name=name, merged_ranges=merged)
            styles: dict[tuple[int, int], tuple[bool, float]] = {}
            style_cols = min(max_c, 25)
            for r_idx in range(1, max_r + 1):
                for c_idx in range(1, style_cols + 1):
                    cell = ws.cell(r_idx, c_idx)
                    if cell.value is None:
                        continue
                    bold = bool(cell.font and cell.font.bold)
                    indent = float(cell.alignment.indent or 0.0) if cell.alignment else 0.0
                    if bold or indent:
                        styles[(r_idx, c_idx)] = (bold, indent)
            loaded[name] = (grid, styles)
        return loaded
    finally:
        wb.close()


def ensure_xlsx(path: Path, cache_dir: Path) -> Path:
    """Convierte .xls/.xlsb/.ods a .xlsx usando LibreOffice headless con caché por mtime/size."""
    suffix = path.suffix.lower()
    if suffix in {".xlsx", ".xlsm"}:
        return path
    stat = path.stat()
    key = hashlib.sha1(f"{path}|{stat.st_mtime_ns}|{stat.st_size}".encode()).hexdigest()[:16]
    out_dir = cache_dir / key
    target = out_dir / f"{path.stem}.xlsx"
    if target.exists():
        return target
    out_dir.mkdir(parents=True, exist_ok=True)
    profile = Path("/tmp/ine_lo_profile")
    command = [
        "soffice",
        f"-env:UserInstallation=file://{profile}",
        "--headless",
        "--convert-to",
        "xlsx",
        "--outdir",
        str(out_dir),
        str(path),
    ]
    result = subprocess.run(command, capture_output=True, text=True, timeout=240, check=False)
    if result.returncode != 0 or not target.exists():
        candidates = list(out_dir.glob("*.xlsx"))
        if candidates:
            return candidates[0]
        raise RuntimeError((result.stderr or result.stdout or "LibreOffice no generó XLSX").strip())
    return target


def _read_catalog(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


class FamilyOutput:
    """Acumula salidas por familia, deduplica observaciones y exporta CSV/Parquet <= 45 MB."""

    def __init__(self, out_dir: Path, resume: bool, keep_parts: bool) -> None:
        self.out_dir = out_dir
        self.out_dir.mkdir(parents=True, exist_ok=True)
        self.parts_dir = out_dir / "partes"
        if keep_parts:
            self.parts_dir.mkdir(parents=True, exist_ok=True)
        self.keep_parts = keep_parts
        self.archivos_path = out_dir / "archivos.csv"
        self.datos_path = out_dir / "datos.csv"
        self.parquet_path = out_dir / "datos.parquet"
        self.archivos: dict[tuple[str, str], dict[str, str]] = {}
        if resume and self.archivos_path.exists():
            for row in _read_catalog(self.archivos_path):
                self.archivos[(row.get("archivo", ""), row.get("hoja", ""))] = row
        self.frame: pd.DataFrame | None = None
        self.buffer: list[pd.DataFrame] = []
        if resume and self.parquet_path.exists():
            self.frame = pd.read_parquet(self.parquet_path)
        elif resume and self.datos_path.exists():
            str_cols = {
                col: str
                for col in (
                    "familia",
                    "archivo",
                    "hoja",
                    "serie_id",
                    "serie",
                    "fecha",
                    "periodo",
                    "unidad",
                    "publicacion",
                    "metodo",
                )
            }
            self.frame = pd.read_csv(self.datos_path, dtype=str_cols, low_memory=False)
        self.rows = 0

    def done(self, archivo: str, hoja: str) -> bool:
        row = self.archivos.get((archivo, hoja))
        return bool(row and row.get("estado") == "ok")

    def record(
        self, archivo: str, hoja: str, estado: str, filas: int, metodo: str, error: str = ""
    ) -> None:
        self.archivos[(archivo, hoja)] = {
            "archivo": archivo,
            "hoja": hoja,
            "estado": estado,
            "filas": str(filas),
            "metodo": metodo,
            "error": error,
        }

    def add(self, frame: pd.DataFrame, archivo: str, hoja: str, keep_part: bool = False) -> None:
        if keep_part and self.keep_parts:
            safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", f"{archivo}__{hoja}")[-180:]
            frame.to_csv(self.parts_dir / f"{safe}.csv", index=False)
        self.buffer.append(frame)
        self.rows += len(frame)
        if sum(len(part) for part in self.buffer) >= 200_000:
            self.flush()

    def flush(self) -> None:
        if not self.buffer:
            return
        chunk = pd.concat(self.buffer, ignore_index=True)
        self.buffer.clear()
        if self.frame is None:
            self.frame = chunk
        else:
            self.frame = pd.concat([self.frame, chunk], ignore_index=True)
        self.frame["_clave_fecha"] = (
            self.frame["fecha"]
            .fillna("")
            .astype(str)
            .where(
                self.frame["fecha"].fillna("").astype(str).str.len() > 0,
                self.frame["periodo"].fillna("").astype(str),
            )
        )
        self.frame["_clave_fecha"] = self.frame["_clave_fecha"].where(
            self.frame["_clave_fecha"].str.len() > 0,
            self.frame["publicacion"].fillna("").astype(str),
        )
        self.frame["_clave_fecha"] = self.frame["_clave_fecha"].where(
            self.frame["_clave_fecha"].str.len() > 0,
            self.frame["archivo"].astype(str)
            + ":"
            + self.frame["hoja"].astype(str)
            + ":"
            + self.frame["fila"].astype(str)
            + ":"
            + self.frame["columna"].astype(str),
        )
        self.frame = self.frame.sort_values(
            ["serie_id", "_clave_fecha", "publicacion"]
        ).drop_duplicates(["serie_id", "_clave_fecha"], keep="last")

    def finalize(self) -> tuple[pd.DataFrame, str]:
        self.flush()
        if self.frame is None or self.frame.empty:
            self.frame = pd.DataFrame(columns=OUTPUT_COLUMNS)
        frame = self.frame.drop(columns=["_clave_fecha"], errors="ignore")
        if not frame.empty:
            frame = frame.sort_values(["serie_id", "fecha", "publicacion"]).reset_index(drop=True)
        frame.to_csv(self.datos_path, index=False)
        formato = "csv"
        if self.datos_path.stat().st_size > PARQUET_THRESHOLD_BYTES:
            frame.to_parquet(self.parquet_path, index=False, compression="zstd")
            self.datos_path.unlink()
            formato = "parquet"
        elif self.parquet_path.exists():
            self.parquet_path.unlink()

        if not frame.empty:
            series = (
                frame.groupby("serie_id", dropna=False)
                .agg(
                    familia=("familia", "first"),
                    serie=("serie", "first"),
                    unidad=("unidad", "first"),
                    primera_fecha=("fecha", "min"),
                    ultima_fecha=("fecha", "max"),
                    n_observaciones=("valor", "size"),
                    n_archivos=("archivo", "nunique"),
                    publicacion_ultima=("publicacion", "max"),
                )
                .reset_index()
            )
            series.to_csv(self.out_dir / "series.csv", index=False)
        else:
            pd.DataFrame(
                columns=[
                    "serie_id",
                    "familia",
                    "serie",
                    "unidad",
                    "primera_fecha",
                    "ultima_fecha",
                    "n_observaciones",
                    "n_archivos",
                    "publicacion_ultima",
                ]
            ).to_csv(self.out_dir / "series.csv", index=False)

        rows = sorted(self.archivos.values(), key=lambda r: (r["archivo"], r["hoja"]))
        with self.archivos_path.open("w", encoding="utf-8", newline="") as fh:
            writer = csv.DictWriter(
                fh,
                fieldnames=["archivo", "hoja", "estado", "filas", "metodo", "error"],
                lineterminator="\n",
            )
            writer.writeheader()
            writer.writerows(rows)
        return frame, formato


def _select_files(
    catalog: list[dict[str, str]],
    familias: set[str] | None,
    excluir: set[str],
    max_archivos: int,
) -> dict[str, list[dict[str, str]]]:
    grouped: dict[str, list[dict[str, str]]] = {}
    for row in catalog:
        if row.get("procesar") != "si":
            continue
        family = row.get("familia", "")
        if familias and family not in familias:
            continue
        if family in excluir:
            continue
        grouped.setdefault(family, []).append(row)
    for family, rows in grouped.items():
        rows.sort(key=lambda r: (r.get("publicacion", ""), r.get("relpath", "")))
        if max_archivos:
            grouped[family] = rows[:max_archivos]
    return grouped


def _process_family(
    family: str,
    files: list[dict[str, str]],
    docs_dir: Path,
    out_root: Path,
    cache_dir: Path,
    resume: bool,
    force: bool,
    convertir: bool,
    keep_parts: bool,
    min_valores: int,
    verbose: bool,
) -> dict[str, Any]:
    out_dir = out_root / family
    if force and out_dir.exists():
        shutil.rmtree(out_dir)
    output = FamilyOutput(out_dir, resume=resume and not force, keep_parts=keep_parts)
    processed = 0
    errors = 0
    for index, row in enumerate(files, start=1):
        relpath = row.get("relpath", "")
        archivo = row.get("archivo", "")
        source = docs_dir / relpath
        if not source.exists():
            output.record(archivo, "", "error", 0, "", "archivo no existe")
            errors += 1
            continue
        try:
            if source.suffix.lower() in {".xlsx", ".xlsm", ".xls"}:
                workbook_path = source
            elif convertir:
                workbook_path = ensure_xlsx(source, cache_dir)
            else:
                output.record(archivo, "", "omitido", 0, "", "requiere conversion")
                continue
            sheets = load_workbook_grids(workbook_path)
        except Exception as exc:  # noqa: BLE001
            output.record(archivo, "", "error", 0, "", f"{type(exc).__name__}: {exc}")
            errors += 1
            if verbose:
                print(f"  ! {relpath}: {type(exc).__name__}: {exc}")
            continue

        if verbose:
            print(f"  [{index}/{len(files)}] {relpath}")

        data_sheets = [s for s in sheets if not SKIP_SHEET.search(s)]
        for sheet_name in sheets:
            if SKIP_SHEET.search(sheet_name):
                output.record(archivo, sheet_name, "omitido", 0, "", "hoja no tabular")
                continue
            if output.done(archivo, sheet_name):
                continue
            grid, row_styles = sheets[sheet_name]
            try:
                frame, status = extract_sheet(
                    grid=grid,
                    row_styles=row_styles,
                    familia=family,
                    archivo=relpath,
                    hoja=sheet_name,
                    publicacion=row.get("publicacion", ""),
                    num_sheets=len(data_sheets),
                    min_valores=min_valores,
                )
            except Exception as exc:  # noqa: BLE001
                frame = None
                status = f"error:{type(exc).__name__}:{exc}"
            if frame is None:
                output.record(
                    archivo,
                    sheet_name,
                    status,
                    0,
                    "",
                    status if status.startswith("error") else "",
                )
                if status.startswith("error"):
                    errors += 1
                continue
            metodo = str(frame["metodo"].iloc[0]) if not frame.empty else ""
            output.add(frame, relpath, sheet_name, keep_part=True)
            output.record(archivo, sheet_name, "ok", len(frame), metodo)
            processed += 1

    frame, formato = output.finalize()
    hojas_ok = sum(1 for r in output.archivos.values() if r.get("estado") == "ok")
    total_errores = sum(
        1 for r in output.archivos.values() if str(r.get("estado", "")).startswith("error")
    )
    data_file = out_dir / ("datos.parquet" if formato == "parquet" else "datos.csv")
    summary = {
        "familia": family,
        "archivos_entrada": len(files),
        "hojas_ok": hojas_ok,
        "filas": len(frame),
        "series": int(frame["serie_id"].nunique()) if not frame.empty else 0,
        "errores": total_errores,
        "formato": formato,
        "size_bytes": data_file.stat().st_size if data_file.exists() else 0,
    }
    (out_dir / "resumen.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return summary


def main() -> int:
    """Punto de entrada CLI para extraer hojas del INE a formato tidy por familia."""
    data_dir = Path(__file__).resolve().parents[4] / "data"
    parser = argparse.ArgumentParser(description="Normaliza documentos INE en familias tidy.")
    parser.add_argument("--docs", type=Path, default=data_dir / "documentos")
    parser.add_argument("--catalogo", type=Path, default=data_dir / "familias" / "catalogo.csv")
    parser.add_argument("--out", type=Path, default=data_dir / "familias")
    parser.add_argument("--familias", default="")
    parser.add_argument("--excluir-familias", default="")
    parser.add_argument("--max-archivos", type=int, default=0)
    parser.add_argument("--min-valores", type=int, default=3)
    parser.add_argument("--cache", type=Path, default=data_dir / "familias" / ".cache")
    parser.add_argument("--sin-conversion", action="store_true")
    parser.add_argument("--no-resume", action="store_true")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--guardar-partes", action="store_true")
    parser.add_argument("--reclasificar", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()

    if args.reclasificar or not args.catalogo.exists():
        catalog, _ = build_catalog(args.docs)
        args.catalogo.parent.mkdir(parents=True, exist_ok=True)
        write_catalog(catalog, args.catalogo)
    else:
        catalog = _read_catalog(args.catalogo)

    familias = {f.strip() for f in args.familias.split(",") if f.strip()} or None
    excluir = {f.strip() for f in args.excluir_familias.split(",") if f.strip()}
    grouped = _select_files(catalog, familias, excluir, args.max_archivos)
    if args.dry_run:
        for family, rows in sorted(grouped.items()):
            print(f"{family}: {len(rows)} archivos")
            for row in rows[:3]:
                print(f"  - {row['relpath']}")
        return 0

    args.out.mkdir(parents=True, exist_ok=True)
    args.cache.mkdir(parents=True, exist_ok=True)
    summaries = []
    for family, rows in sorted(grouped.items()):
        print(f"[{family}] {len(rows)} archivos")
        summary = _process_family(
            family=family,
            files=rows,
            docs_dir=args.docs,
            out_root=args.out,
            cache_dir=args.cache,
            resume=not args.no_resume,
            force=args.force,
            convertir=not args.sin_conversion,
            keep_parts=args.guardar_partes,
            min_valores=args.min_valores,
            verbose=args.verbose,
        )
        print(
            f"  -> {summary['filas']:,} filas, {summary['series']:,} series, "
            f"{summary['errores']} errores ({summary['formato']})"
        )
        summaries.append(summary)

    series_frames = []
    for summary in summaries:
        path = args.out / summary["familia"] / "series.csv"
        if path.exists():
            series_frames.append(pd.read_csv(path, dtype={"serie_id": str}))
    if series_frames:
        pd.concat(series_frames, ignore_index=True).to_csv(
            args.out / "catalogo_series.csv", index=False
        )
    (args.out / "resumen_familias_datos.json").write_text(
        json.dumps(
            {
                "familias": summaries,
                "total_filas": sum(s["filas"] for s in summaries),
                "total_series": sum(s["series"] for s in summaries),
                "total_errores": sum(s["errores"] for s in summaries),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
