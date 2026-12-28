---
type: Software Pipeline
title: ine_tidy_families.py — normalización tidy de familias INE
description: Lee libros XLSX con openpyxl y XLS heredados de forma nativa con xlrd, detecta layouts long/wide/category con unpivotr y genera 15 paneles tidy en CSV o Parquet (<45 MB).
resource: /pipeline/scripts/04_tidy/ine_tidy_families.py
tags:
- python
- etl
- unpivotr
- tidy-data
- parquet
- ine
- "TLP:CLEAR"
generated:
  by: process:ine_tidy_families.py/1.0
  at: '2026-12-27T05:57:00Z'
status: draft
stale_after: '2027-06-30T00:00:00Z'
sources:
- id: portal-ine
  resource: https://www.ine.gob.bo/
  title: Portal web del Instituto Nacional de Estadística (INE)
  author: org:ine-bolivia
  last_modified: '2026-11-18T00:00:00Z'
executor:
  resource: /pipeline/scripts/04_tidy/ine_tidy_families.py
attester:
  resource: /pipeline/scripts/04_tidy/ine_tidy_families.py
x-odkn:
  labels:
    pref_label:
      es: Etapa 04 — ine_tidy_families.py
      en: Stage 04 — ine_tidy_families.py
  lineage:
  - relation: prov:used
    path: /resources/familias_catalogo.md
    engine: python
    job: ine_tidy_families.py
    repository: https://github.com/andres-chirinos/ine-data
  relations:
  - predicate: skos:related
    path: /datasets/familias_documentos_ine.md
  - predicate: skos:related
    path: /pipeline/ine_families.md
---

# ine_tidy_families.py — normalización tidy de familias INE

## Description & Domain Context

Etapa 04 del flujo. Consume el catálogo generado por [ine_families.py](ine_families.md) sobre los libros descargados del portal INE,[^portal-ine] lee libros `.xlsx`/`.xlsm` con `openpyxl` y `.xls` heredados de forma nativa con `xlrd` (coercionando celdas numéricas enteras a `int` y preservando fechas Excel, celdas combinadas y estilos de jerarquía; con respaldo de LibreOffice `soffice` para `.xlsb`/`.ods`), analiza cada hoja no informativa con `unpivotr` (o su capa autocontenida integrada cuando `unpivotr` no está instalado) y produce un panel tidy por familia con 13 columnas estándar. Si el CSV resultante supera 45 MiB (`47.185.920` bytes), lo convierte automáticamente a Parquet con compresión Zstandard (`zstd`).

* **Script:** [scripts/04_tidy/ine_tidy_families.py](scripts/04_tidy/ine_tidy_families.py)
* **SHA-256:** `sha256:d7bd25c9468d7aa8a9c313a944c73d6990d635f9d511409e34a4c3e54468cdba`
* **Dependencias:** declaradas en `pyproject.toml` (`pandas`, `openpyxl`, `xlrd`, `pyarrow`); compatible con `unpivotr` externo (`UNPIVOTR_SRC`) y ejecutable de forma autocontenida sin rutas locales.
* **Pruebas unitarias:** [scripts/04_tidy/tests/test_ine_tidy_families.py](scripts/04_tidy/tests/test_ine_tidy_families.py)

## Operational Interaction & Example Queries

```bash
uv sync

# Corrida completa para todas las familias
uv run python knowledge/pipeline/scripts/04_tidy/ine_tidy_families.py

# Prueba acotada de una familia sin reconvertir XLS
uv run python knowledge/pipeline/scripts/04_tidy/ine_tidy_families.py \
  --familias precios_ipc \
  --max-archivos 2 \
  --sin-conversion
```

| Opción | Efecto |
| :--- | :--- |
| `--docs` | Corpus descargado (`data/documentos`). |
| `--catalogo` | Catálogo CSV de entrada (`data/familias/catalogo.csv`). |
| `--out` | Directorio raíz de salida (`data/familias`). |
| `--familias` | Subconjunto de familias separado por comas. |
| `--excluir-familias` | Familias a omitir. |
| `--max-archivos` | Límite de archivos por familia. |
| `--min-valores` | Mínimo de observaciones para aceptar una hoja (`3`). |
| `--cache` | Caché temporal de conversión `.xlsb`/`.ods` → `.xlsx`. |
| `--sin-conversion` | Omite conversión con LibreOffice. |
| `--no-resume` / `--force` | Ignora salidas previas o regenera desde cero. |
| `--guardar-partes` | Guarda un CSV intermedio por hoja en `partes/`. |
| `--reclasificar` | Recalcula el catálogo llamando a `build_catalog`. |
| `--dry-run` / `--verbose` | Lista plan de ejecución o detalla cada hoja. |

## Data Dictionary & Semantic Anchors

Cada familia genera `datos.csv` o `datos.parquet` con 13 columnas: `familia`, `archivo`, `hoja`, `serie_id`, `serie`, `fecha`, `periodo`, `valor`, `unidad`, `publicacion`, `metodo`, `fila`, `columna`; además de `series.csv`, `archivos.csv` y `resumen.json`. En la raíz de `data/familias/` consolida `catalogo_series.csv` y `resumen_familias_datos.json`.

## Methodology, Scope & Biases

* **Resultados consolidados:** 15 familias, **1.141.568 filas**, **17.543 series** y **0 errores** (`comercio_exterior` y `precios_ipc` exportados en Parquet; las 13 familias restantes en CSV bajo 45 MB).
* **Integridad temporal y jerárquica:** analiza encabezados ISO `YYYY-MM-DD`, `DD/MM/YYYY` y `datetime` antes de `YEAR_RE` con validación calendario, coerciona enteros `XL_CELL_NUMBER` en `.xls`, nunca asume el año en curso para etiquetas de mes sin año, repara bloques anuales sub-anuales duplicados consecutivos (`2024, 2026(p), 2026(p)` → `2025`) sin alterar tablas anuales repetidas, reinicia la pila jerárquica entre bloques de sección encabezados por año, corrige mojibake UTF-8, omite columnas de marcas de nota al pie sin encabezado dimensional y hojas auxiliares de gráficos (`SKIP_SHEET`), asigna `Porcentaje` a hojas de variación porcentual ICC y preserva la moneda (`Bolivianos / <empaque>`) en cuadros de precios.
* **Deduplicación:** conserva la última publicación (`keep="last"`) por clave `(serie_id, _clave_fecha)`.

[^portal-ine]: Portal web institucional del INE Bolivia (`www.ine.gob.bo`).
