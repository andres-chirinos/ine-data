---
type: Software Pipeline
title: ine_tidy_families.py — normalización tidy de familias INE
description: Convierte hojas XLS antiguas con LibreOffice, detecta layouts long/wide/category con unpivotr y genera 15 paneles tidy en CSV o Parquet (<45 MB).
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
  at: '2026-11-18T21:19:00Z'
verified:
- by: process:ine_tidy_families.py/1.0
  at: '2026-11-18T21:19:00Z'
status: stable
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

Etapa 04 del flujo. Consume el catálogo generado por [ine_families.py](ine_families.md) sobre los libros descargados del portal INE,[^portal-ine] convierte los libros `.xls` heredados a `.xlsx` mediante LibreOffice (`soffice`) en una caché temporal, analiza cada hoja no informativa con `unpivotr` (`Grid`, `TableFlattener`) y produce un panel tidy por familia con 13 columnas estándar. Si el CSV resultante supera 45 MiB (`47.185.920` bytes), lo convierte automáticamente a Parquet con compresión Zstandard (`zstd`).

* **Script:** [scripts/04_tidy/ine_tidy_families.py](scripts/04_tidy/ine_tidy_families.py)
* **SHA-256:** `sha256:bdfabdbc20bea47af4f7976c3b04bc9cc58f6075f13747bec1f52869b1e07883`
* **Dependencias:** [scripts/04_tidy/requirements.txt](scripts/04_tidy/requirements.txt) y `unpivotr` (`UNPIVOTR_SRC`, por defecto `/home/andreschirinos/Proyectos/unpivotr-clone/src`).
* **Pruebas unitarias:** [scripts/04_tidy/tests/test_ine_tidy_families.py](scripts/04_tidy/tests/test_ine_tidy_families.py)

## Operational Interaction & Example Queries

```bash
pip install -r knowledge/pipeline/scripts/04_tidy/requirements.txt

# Corrida completa para todas las familias
python3 knowledge/pipeline/scripts/04_tidy/ine_tidy_families.py

# Prueba acotada de una familia sin reconvertir XLS
python3 knowledge/pipeline/scripts/04_tidy/ine_tidy_families.py \
  --familias precios_ipc \
  --max-archivos 2 \
  --sin-conversion
```

| Opción | Efecto |
| :--- | :--- |
| `--docs` | Corpus descargado (`knowledge/data/documentos`). |
| `--catalogo` | Catálogo CSV de entrada (`knowledge/data/familias/catalogo.csv`). |
| `--out` | Directorio raíz de salida (`knowledge/data/familias`). |
| `--familias` | Subconjunto de familias separado por comas. |
| `--excluir-familias` | Familias a omitir. |
| `--max-archivos` | Límite de archivos por familia. |
| `--min-valores` | Mínimo de observaciones para aceptar una hoja (`3`). |
| `--cache` | Caché temporal de conversión `.xls` → `.xlsx`. |
| `--sin-conversion` | Omite conversión con LibreOffice. |
| `--no-resume` / `--force` | Ignora salidas previas o regenera desde cero. |
| `--guardar-partes` | Guarda un CSV intermedio por hoja en `partes/`. |
| `--reclasificar` | Recalcula el catálogo llamando a `build_catalog`. |
| `--dry-run` / `--verbose` | Lista plan de ejecución o detalla cada hoja. |

## Data Dictionary & Semantic Anchors

Cada familia genera `datos.csv` o `datos.parquet` con 13 columnas: `familia`, `archivo`, `hoja`, `serie_id`, `serie`, `fecha`, `periodo`, `valor`, `unidad`, `publicacion`, `metodo`, `fila`, `columna`; además de `series.csv`, `archivos.csv` y `resumen.json`. En la raíz de `data/familias/` consolida `catalogo_series.csv` y `resumen_familias_datos.json`.

## Methodology, Scope & Biases

* **Resultados consolidados:** 15 familias, **700.965 filas**, **17.567 series** y **0 errores** (`comercio_exterior` y `precios_ipc` exportados en Parquet; las 13 familias restantes en CSV bajo 45 MB).
* **Deduplicación:** conserva la última publicación (`keep="last"`) por clave `(serie_id, _clave_fecha)`.
* **Hojas descartadas:** omite portadas, índices, notas metodológicas (`SKIP_SHEET`) y plantillas de formularios (`FORM_WORDS`).

[^portal-ine]: Portal web institucional del INE Bolivia (`www.ine.gob.bo`).
