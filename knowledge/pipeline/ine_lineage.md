---
type: Software Pipeline
title: ine_lineage.py — linaje completo en datapackage.json con datamesh-sdk
description: Construye datapackage.json con metadatos, recursos de ANDA, catálogo WordPress, familias y linaje estricto hacia respaldos permanentes validado por datamesh-sdk.
resource: /pipeline/scripts/06_linaje/ine_lineage.py
tags:
- python
- linaje
- datamesh
- prov-o
- ine
- "TLP:CLEAR"
generated:
  by: process:ine_lineage.py/1.0
  at: '2026-11-18T22:00:00Z'
verified:
- by: process:ine_lineage.py/1.0
  at: '2026-11-18T22:00:00Z'
status: stable
stale_after: '2027-06-30T00:00:00Z'
sources:
- id: datamesh-sdk
  resource: https://github.com/datosbolivia/datamesh
  title: datamesh-sdk (DatasetLineageUseCase)
  author: team:ine-data
  last_modified: '2026-11-18T00:00:00Z'
executor:
  resource: /pipeline/scripts/06_linaje/ine_lineage.py
attester:
  resource: /pipeline/scripts/06_linaje/ine_lineage.py
x-odkn:
  labels:
    pref_label:
      es: Etapa 06 — ine_lineage.py
      en: Stage 06 — ine_lineage.py
  lineage:
  - relation: prov:used
    path: /pipeline/ine_archive.md
    engine: python
    job: ine_lineage.py
    repository: https://github.com/andres-chirinos/ine-data
  - relation: prov:used
    path: /pipeline/ine_tidy_families.md
    engine: python
    job: ine_lineage.py
    repository: https://github.com/andres-chirinos/ine-data
  relations:
  - predicate: skos:related
    path: /datasets/catalogo_anda_ine.md
  - predicate: skos:related
    path: /datasets/familias_documentos_ine.md
---

# ine_lineage.py — linaje completo en datapackage.json con datamesh-sdk

## Description & Domain Context

Etapa 06 del flujo. Genera y actualiza de forma idempotente [datapackage.json](../datapackage.json) (`name: "ine_bolivia_estadisticas"`) registrando:

1. **Recursos de ANDA y catálogo:** `anda_estudios`, `anda_materiales_relacionados`, `anda_bitacora_microdatos` (trazados a [ine_anda_scraper.py](ine_anda_scraper.md)), `wp_catalogo_documentos` (trazado a [ine_wp_scraper.py](ine_wp_scraper.md)), `familias_catalogo` y `familias_resumen` (trazados a [ine_families.py](ine_families.md)).
2. **Recursos de las 15 familias (`familia_<nombre>`):** registra tamaño, formato (`csv` o `parquet`), SHA-256, filas, series, fuentes documentales usadas (`archivo`) con puntero permanente obligatorio desde [ine_archive.py](ine_archive.md) y transformaciones ([ine_families.py](ine_families.md) e [ine_tidy_families.py](ine_tidy_families.md)).

Posteriormente construye el DAG con `DatasetLineageUseCase` de `datamesh-sdk`[^datamesh-sdk] y falla con código distinto de cero si falta algún puntero permanente o si cualquier recurso queda sin origen aguas arriba.

* **Script:** [scripts/06_linaje/ine_lineage.py](scripts/06_linaje/ine_lineage.py)
* **SHA-256:** `sha256:76190a19b2c79141fa937f9be82c7c2cf5a535d8651458a657d908387b70bfe0`
* **Dependencias:** [scripts/06_linaje/requirements.txt](scripts/06_linaje/requirements.txt)
* **Pruebas unitarias:** [scripts/06_linaje/tests/test_ine_lineage.py](scripts/06_linaje/tests/test_ine_lineage.py)

## Operational Interaction & Example Queries

```bash
pip install -r knowledge/pipeline/scripts/06_linaje/requirements.txt

# Construye datapackage.json y valida el grafo de linaje
python3 knowledge/pipeline/scripts/06_linaje/ine_lineage.py

# Exporta además el diagrama Mermaid
python3 knowledge/pipeline/scripts/06_linaje/ine_lineage.py --mermaid linaje.mmd
```

| Opción | Efecto |
| :--- | :--- |
| `--package` | Ruta de `datapackage.json` (`knowledge/datapackage.json`). |
| `--docs` | Directorio con `manifiesto.csv` y `archivo.csv`. |
| `--familias` | Directorio con las salidas normalizadas por familia. |
| `--mermaid` | Archivo de salida opcional con el grafo en formato Mermaid. |

La ruta del SDK se configura vía `DATAMESH_SDK` (por defecto `/home/andreschirinos/Proyectos/datamesh-sdk/bindings/python`).

## Methodology, Scope & Biases

* **Validación estricta de respaldo:** lanza `ValueError` si alguna fuente documental de `familia_*` carece de puntero válido en `archive.org/download/` o `web.archive.org/web/`.
* **Idempotente:** regenera los 6 recursos base y los 15 recursos `familia_*` manteniendo intactos otros recursos adicionales si existieran.
* **Estado actual:** 21 recursos validados (6 base + 15 `familia_*`), 115 fuentes crudas con respaldo permanente en Internet Archive (100%), grafo `datamesh-sdk` de 167 nodos y 249 aristas con 0 recursos sin origen aguas arriba.

[^datamesh-sdk]: `datamesh-sdk` (`DatasetLineageUseCase`, `github.com/datosbolivia/datamesh`).
