---
type: Tabular Resource
title: familias_catalogo.csv — clasificación documental en familias INE
description: Una fila por cada uno de los 120 archivos descargados del portal INE, con su familia temática asignada, estado de procesamiento y metadatos de descarga.
resource: https://raw.githubusercontent.com/andres-chirinos/ine-data/main/data/familias_catalogo.csv
tags:
- csv
- catalogo
- familias
- clasificacion
- ine
- "TLP:CLEAR"
generated:
  by: process:ine_families.py/1.0
  at: '2026-11-18T20:26:00Z'
verified:
- by: process:ine_families.py/1.0
  at: '2026-11-18T20:26:00Z'
status: stable
stale_after: '2027-06-30T00:00:00Z'
sources:
- id: portal-ine
  resource: https://www.ine.gob.bo/
  title: Portal web del Instituto Nacional de Estadística (INE)
  author: org:ine-bolivia
  last_modified: '2026-11-18T00:00:00Z'
- id: contrato-dp
  resource: /datasets/datapackage.yaml
  title: Data Package Frictionless v2.0 del bundle INE Bolivia
x-odkn:
  labels:
    pref_label:
      es: familias_catalogo.csv — catálogo clasificado de archivos INE
      en: familias_catalogo.csv — classified INE files catalog
  metadata:
  - path: /datasets/datapackage.yaml
    sha256: 5564328eb6fdc95d379741045eb88cdf7e426e7bf8e005b110b0d242d88d690b
    standard: datapackage/2.0
    format: yaml
  contracts:
  - path: /datasets/familias_catalogo.schema.json
    sha256: 63e166c876483cc5b78a2eb767f72142861b4b8f3e7b469c532f7497d5b33d7e
    standard: tableschema/2.0
    format: json
  distributions:
  - ref: https://raw.githubusercontent.com/andres-chirinos/ine-data/main/data/familias_catalogo.csv
    sha256: 91170f183cb1e7976db0496935574a276b5daf54a886e191dcf8a85b10a0201a
    byte_size: 38727
    media_type: text/csv
    format: csv
  lineage:
  - relation: prov:wasDerivedFrom
    path: /resources/wp_catalogo.md
  - relation: prov:wasGeneratedBy
    path: /pipeline/ine_families.md
    engine: python
    job: ine_families.py
    repository: https://github.com/andres-chirinos/ine-data
  relations:
  - predicate: skos:broader
    path: /datasets/familias_documentos_ine.md
  - predicate: skos:related
    path: /variables/familia.md
---

# familias_catalogo.csv

## Contexto y Alcance

Catálogo clasificado de entrada para la normalización tabular por familias.[^portal-ine] Evalúa los **120 archivos** de `manifiesto.csv`: marca **115 como procesables** en **15 familias temáticas**, excluye **1 formulario/plantilla** (`FORMATO-INFORME-MENSUAL-EVENTUAL-2023.xlsx`) y excluye **4 diccionarios de base de datos** sin series temporales (`DICCIONARIO BD-*`). Se publica de forma idéntica en `data/familias_catalogo.csv` y `data/familias/catalogo.csv`.

## Contrato Técnico y Semántica

El esquema físico de las **14 columnas** se declara exclusivamente en [familias_catalogo.schema.json](../datasets/familias_catalogo.schema.json) y [datapackage.yaml](../datasets/datapackage.yaml).[^contrato-dp]

* **Clasificación controlada:** consulte [Variable `familia`](../variables/familia.md) y [Familias Temáticas](../classifications/familias_tematicas.md).
* **Distribución física en el repositorio:** `data/familias_catalogo.csv` (120 filas, 38.727 bytes, UTF-8 LF).
* Precauciones sobre clasificación heurística en [limitaciones](../references/limitaciones.md).

[^portal-ine]: Portal institucional del INE Bolivia (`www.ine.gob.bo`).
[^contrato-dp]: Descriptor Frictionless `datasets/datapackage.yaml` y `familias_catalogo.schema.json`.
