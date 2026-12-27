"""Comprehensive pytest integrity suite for scripts/export_explorer_data.py (F8–F9)."""

from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import export_explorer_data as exporter  # noqa: E402

DATA_DIR = REPO_ROOT / "data"
KNOWLEDGE_DIR = REPO_ROOT / "knowledge"

EXPECTED_DEPT_COUNTS = {
    "01": 1020,
    "02": 1594,
    "03": 1314,
    "04": 826,
    "05": 885,
    "06": 856,
    "07": 1198,
    "08": 799,
    "09": 730,
}

FORBIDDEN_UI_PATTERNS = (
    r"\bmetadatos\s+DDI\b",
    r"\bDDI\b",
    r"\bform_model\b",
    r"\blicensed\b",
    r"\bODKN\b",
    r"\bOKF\b",
    r"\bParquet\b",
    r"\bJSON\b",
    r"\[IPMC_",
    r"\[IPC_",
    r"\[INDGRAL\]",
    r"\b3010301\b",
    r"\b3\.05\.01\.04\b",
    r"\bvitacora_es\b",
    r"\b[A-Za-z]+_[A-Za-z0-9_]+\b",
)


@pytest.fixture(scope="module")
def exported_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    out_dir = tmp_path_factory.mktemp("explorer_export")
    exporter.export_explorer_data(
        data_dir=DATA_DIR,
        knowledge_dir=KNOWLEDGE_DIR,
        out_dir=out_dir,
    )
    return out_dir


def test_ssot_reads_knowledge_classifications_and_crosswalk() -> None:
    families = exporter.load_family_taxonomy(KNOWLEDGE_DIR)
    csv_families = list(
        csv.DictReader((KNOWLEDGE_DIR / "classifications" / "familias_tematicas.csv").open(encoding="utf-8"))
    )
    assert len(families) == 15
    assert set(families.keys()) == {r["code"].strip() for r in csv_families}

    access = exporter.load_access_taxonomy(KNOWLEDGE_DIR)
    assert set(access.keys()) == {
        "libre_directo",
        "libre_redatam",
        "pedible_login_publico",
        "pedible_solicitud_ine",
        "pedible_licencia",
    }
    assert access["libre_directo"][1] == "Libre"
    assert access["pedible_solicitud_ine"][1] == "Pedible"

    dept_rules, literal_multi_re = exporter.load_geographic_rules(KNOWLEDGE_DIR)
    assert [code for code, _, _, _ in dept_rules] == [f"{i:02d}" for i in range(1, 10)]
    assert literal_multi_re.search("BOLIVIA: TURISMO | Resto de Departamentos")
    assert literal_multi_re.search("BOLIVIA: EIA | Varios Departamentos")


def test_classify_geography_edge_cases() -> None:
    dept_rules, literal_multi_re = exporter.load_geographic_rules(KNOWLEDGE_DIR)

    # Kanata -> 03 Cochabamba (N:1)
    assert exporter.classify_geography(
        "REGION METROPOLITANA KANATA (2): PRECIOS PROMEDIO SEGÚN PRODUCTOS, 2018 - 2026 | Pan",
        dept_rules,
        literal_multi_re,
    ) == ("Departamental", "03", "Cochabamba")

    # Trinidad and Tobago -> Internacional (NOT 08 Beni)
    assert exporter.classify_geography(
        "AMÉRICA LATINA Y EL CARIBE: ÍNDICE DE DESARROLLO HUMANO | Trinidad and Tobago",
        dept_rules,
        literal_multi_re,
    ) == ("Internacional", "", "")

    # World commodities -> Internacional
    assert exporter.classify_geography(
        "PRECIOS INTERNACIONALES MENSUALES DE LOS PRINCIPALES PRODUCTOS BÁSICOS (COMMODITIES) | Estaño",
        dept_rules,
        literal_multi_re,
    ) == ("Internacional", "", "")

    # Valid Bolivian IPC international phone/postage item -> stays Departamental (NOT dropped as Internacional!)
    assert exporter.classify_geography(
        "LA PAZ: PRECIOS PROMEDIO | Llamada telefónica internacional",
        dept_rules,
        literal_multi_re,
    ) == ("Departamental", "02", "La Paz")

    # Río Beni hydro gauge -> excluded from 08 Beni
    assert exporter.classify_geography(
        "BOLIVIA: PROMEDIO DE CAUDALES, POR PUNTO DE CONTROL Y RÍO | Rurrenabaque | Beni",
        dept_rules,
        literal_multi_re,
    ) == ("Nacional", "", "")

    # Multi-department list -> Multidepartamental (NOT Chuquisaca / La Paz!)
    assert exporter.classify_geography(
        "CHUQUISACA, ORURO, POTOSÍ, TARIJA, BENI Y PANDO - ÁREA URBANA: EMPLEO | Total",
        dept_rules,
        literal_multi_re,
    ) == ("Multidepartamental", "", "")

    assert exporter.classify_geography(
        "LA PAZ, COCHABAMBA, SANTA CRUZ: EMPLEO | Total",
        dept_rules,
        literal_multi_re,
    ) == ("Multidepartamental", "", "")

    # Literal multi-department labels -> Multidepartamental
    assert exporter.classify_geography(
        "BOLIVIA: TURISMO | Resto de Departamentos",
        dept_rules,
        literal_multi_re,
    ) == ("Multidepartamental", "", "")

    assert exporter.classify_geography(
        "BOLIVIA: ESTUDIOS DE IMPACTO AMBIENTAL | Varios Departamentos",
        dept_rules,
        literal_multi_re,
    ) == ("Multidepartamental", "", "")


def test_summary_kpis_cuadros_and_date_invariants(exported_dir: Path) -> None:
    summary = json.loads((exported_dir / "summary.json").read_text(encoding="utf-8"))
    kpis = summary["kpis"]

    assert kpis["total_observaciones"] == 1_141_568
    assert kpis["total_series"] == 17_543
    assert kpis["total_familias"] == 15
    assert kpis["familias_temporales"] == 13
    assert kpis["familias_transversales"] == 2
    assert kpis["total_cuadros"] == 115
    assert kpis["total_estudios"] == 121
    assert kpis["estudios_libres"] == 34
    assert kpis["estudios_pedibles"] == 87
    assert kpis["total_materiales"] == 805
    assert kpis["series_departamentales"] == 9_222
    assert kpis["series_multidepartamentales"] == 141
    assert kpis["series_internacionales"] == 491
    assert kpis["fecha_min"] == "1980-01-01"
    assert kpis["fecha_max"] <= "2026-11-18"
    assert kpis["fecha_max"] != "2026-12-01"

    # Every family has Cuadros (archivos) > 0 and sum == 115
    assert len(summary["familias"]) == 15
    assert all(f["archivos"] > 0 for f in summary["familias"])
    assert sum(f["archivos"] for f in summary["familias"]) == 115

    # Check tablas/familias_resumen.csv Cuadros column
    resumen_csv = list(csv.DictReader((exported_dir / "tables" / "familias_resumen.csv").open(encoding="utf-8")))
    assert len(resumen_csv) == 15
    assert all(int(r["Cuadros"]) > 0 for r in resumen_csv)
    assert sum(int(r["Cuadros"]) for r in resumen_csv) == 115


def test_territorio_exact_parity_and_por_familia_obs(exported_dir: Path) -> None:
    terr = json.loads((exported_dir / "territorio.json").read_text(encoding="utf-8"))
    deptos = terr["departamentos"]
    assert len(deptos) == 9

    counts = {d["codigo"]: d["series"] for d in deptos}
    assert counts == EXPECTED_DEPT_COUNTS
    assert sum(counts.values()) == 9_222

    # Cochabamba includes Kanata (336 precios_ipc series) -> precios_ipc >= 890
    cbb = next(d for d in deptos if d["codigo"] == "03")
    assert cbb["por_familia"]["precios_ipc"] >= 890

    # Every department exports por_familia_obs summing exactly to observaciones
    for d in deptos:
        assert "por_familia_obs" in d
        assert set(d["por_familia_obs"].keys()) == set(d["por_familia"].keys())
        assert sum(d["por_familia_obs"].values()) == d["observaciones"]
        assert sum(d["por_familia"].values()) == d["series"]
        assert d["familias_activas"] == len(d["por_familia"])

    # Multidepartamental section present and exact
    multi = terr["multidepartamental"]
    assert multi["series"] == 141
    assert multi["observaciones"] > 0
    assert sum(multi["por_familia"].values()) == 141
    assert sum(multi["por_familia_obs"].values()) == multi["observaciones"]
    assert "Kanata" in multi["nota"]


def test_stratified_series_diversity_uniqueness_and_exclusions(exported_dir: Path) -> None:
    catalog = json.loads((exported_dir / "series_catalog.json").read_text(encoding="utf-8"))
    by_fam: dict[str, list[dict]] = defaultdict(list)
    for item in catalog:
        by_fam[item["familia_slug"]].append(item)

    # 1-obs cross-sectional families excluded from /series/
    assert "atencion_usuario" not in by_fam
    assert "matrices_insumo_producto" not in by_fam
    assert not (exported_dir / "series_samples" / "atencion_usuario.json").exists()
    assert not (exported_dir / "series_samples" / "matrices_insumo_producto.json").exists()

    # All 13 temporal families present
    assert len(by_fam) == 13

    for slug, items in by_fam.items():
        # 100% unique display labels per family
        etiquetas = [x["etiqueta"] for x in items]
        assert len(set(etiquetas)) == len(etiquetas), f"Duplicate etiquetas in {slug}"

        # All temporal (obs >= 2) and valid dates <= 2026-11-18
        sample = json.loads((exported_dir / "series_samples" / f"{slug}.json").read_text(encoding="utf-8"))
        for item in items:
            assert item["observaciones"] >= 2, f"1-obs series leaked into {slug}: {item['id']}"
            assert item["fin"] <= "2026-11-18", f"Future date in {slug}: {item['fin']}"
            pts = sample["series"][item["id"]]
            assert len(pts) >= 2
            assert all(p["fecha"] <= "2026-11-18" for p in pts if p["fecha"])

    # Kill "todo Cobija": precios_ipc must cover ALL 9 Bolivian departments with no monoculture
    ipc_depts = Counter(x["departamento_codigo"] for x in by_fam["precios_ipc"] if x["departamento_codigo"])
    assert set(ipc_depts.keys()) == {f"{i:02d}" for i in range(1, 10)}
    assert max(ipc_depts.values()) <= 5, f"Department monoculture in precios_ipc: {ipc_depts}"

    # comercio_exterior must include Bolivian trade (not 100% commodities)
    comex_ambitos = Counter(x["ambito"] for x in by_fam["comercio_exterior"])
    assert comex_ambitos["Nacional"] >= 30
    assert comex_ambitos["Internacional"] <= 6

    # demografia_salud_educacion must cover all 9 departments and multiple topics
    demo_depts = {x["departamento_codigo"] for x in by_fam["demografia_salud_educacion"] if x["departamento_codigo"]}
    assert demo_depts == {f"{i:02d}" for i in range(1, 10)}
    demo_text = " ".join(x["nombre"].lower() for x in by_fam["demografia_salud_educacion"])
    assert "salud" in demo_text
    assert "educación" in demo_text or "instrucción" in demo_text
    assert "población" in demo_text or "nacimiento" in demo_text

    # agropecuaria_produccion & turismo_servicios cover all 9 departments
    for slug in ("agropecuaria_produccion", "turismo_servicios", "encuestas_sociales"):
        depts = {x["departamento_codigo"] for x in by_fam[slug] if x["departamento_codigo"]}
        assert depts == {f"{i:02d}" for i in range(1, 10)}, f"Missing depts in {slug}: {depts}"


def test_cross_sectional_families_and_year_columns_in_datos(exported_dir: Path) -> None:
    ds_index = json.loads((exported_dir / "datasets_index.json").read_text(encoding="utf-8"))
    by_id = {d["id"]: d for d in ds_index}

    # Cross-sectional families intact and downloadable in /datos/
    assert "atencion_usuario" in by_id
    assert "matrices_insumo_producto" in by_id
    assert (exported_dir / by_id["atencion_usuario"]["archivo"]).is_file()
    assert (exported_dir / by_id["matrices_insumo_producto"]["archivo"]).is_file()
    assert by_id["atencion_usuario"]["filas"] == 2304
    assert by_id["matrices_insumo_producto"]["filas"] == 2089

    # Explicit year_columns / column_types so /datos/ never formats years with dots
    assert "Inicio" in by_id["familias_resumen"]["year_columns"]
    assert "Fin" in by_id["familias_resumen"]["year_columns"]
    assert by_id["familias_resumen"]["column_types"]["Inicio"] == "year"
    assert by_id["familias_resumen"]["column_types"]["Fin"] == "year"
    assert "Año" in by_id["bitacora_descargas"]["year_columns"]
    assert by_id["bitacora_descargas"]["column_types"]["Año"] == "year"


def test_editorial_sanitization_and_raw_csv_preservation(exported_dir: Path) -> None:
    # 1. Public JSON & previews must have ZERO forbidden jargon / raw codes / snake_case
    json_files = [
        exported_dir / "series_catalog.json",
        exported_dir / "catalogo_anda.json",
        exported_dir / "materiales_anda.json",
        exported_dir / "search_index.json",
        *sorted((exported_dir / "previews").glob("*.json")),
    ]
    skip_keys = {"id", "familia_slug", "codigo", "Código", "Código asociado", "url", "url_ficha", "href", "Enlace", "departamento_codigo"}

    for path in json_files:
        payload = json.loads(path.read_text(encoding="utf-8"))
        for row in payload:
            for k, v in row.items():
                if k in skip_keys or not isinstance(v, str):
                    continue
                for pat in FORBIDDEN_UI_PATTERNS:
                    assert not re.search(pat, v, re.I), (
                        f"Forbidden pattern {pat!r} leaked in {path.name}[{k!r}]: {v!r}"
                    )

    # 2. Downloadable CSVs MUST preserve raw untouched values from data/
    raw_mats = (exported_dir / "tables" / "materiales_anda.csv").read_text(encoding="utf-8")
    assert "02 CUESTIONARIO_VIOLENCIA_casada" in raw_mats
    assert "Boleta_Comunal" in raw_mats

    raw_bit = (exported_dir / "tables" / "bitacora_descargas.csv").read_text(encoding="utf-8")
    assert "Encuesta de Mejoramiento de condiciones de Vida_2002" in raw_bit
    assert "Encuesta Nacional de Empleo_III_1997" in raw_bit
