---
type: Tabular Resource
title: estudios.csv — catálogo de estudios ANDA del INE
description: Inventario de los 121 estudios de ANDA del INE Bolivia con clasificación de acceso a microdatos, conteo de variables, materiales y enlace con bitácoras libres.
resource: https://raw.githubusercontent.com/andres-chirinos/ine-data/main/data/anda/estudios.csv
tags:
- csv
- anda
- microdatos
- ddi
- ine
- "TLP:CLEAR"
generated:
  by: process:ine_anda_scraper.py/1.0
  at: '2026-11-18T19:41:18Z'
verified:
- by: process:ine_anda_scraper.py/1.0
  at: '2026-11-18T19:41:18Z'
status: stable
stale_after: '2027-06-30T00:00:00Z'
sources:
- id: anda-ine
  resource: https://anda.ine.gob.bo/index.php/api/catalog/search
  title: API de búsqueda del catálogo ANDA INE
  author: org:ine-bolivia
  last_modified: '2026-11-18T00:00:00Z'
- id: contrato-dp
  resource: /datasets/datapackage.yaml
  title: Data Package Frictionless v2.0 del bundle INE Bolivia
x-odkn:
  labels:
    pref_label:
      es: estudios.csv — catálogo ANDA INE
      en: estudios.csv — INE ANDA studies catalog
  metadata:
  - path: /datasets/datapackage.yaml
    sha256: 5564328eb6fdc95d379741045eb88cdf7e426e7bf8e005b110b0d242d88d690b
    standard: datapackage/2.0
    format: yaml
  contracts:
  - path: /datasets/anda_estudios.schema.json
    sha256: 5ef13df2c10102dbe5b1e802785323caa7b9ebd57f23bd5106c3d5ff1a8c8da7
    standard: tableschema/2.0
    format: json
  distributions:
  - ref: https://raw.githubusercontent.com/andres-chirinos/ine-data/main/data/anda/estudios.csv
    sha256: 91944aeebdcecee41ec206412ae3d1dbfdd663ae1e5dbc995f66372b78133f8f
    byte_size: 482435
    media_type: text/csv
    format: csv
  lineage:
  - relation: prov:wasDerivedFrom
    ref: https://anda.ine.gob.bo/index.php/api/catalog/search
  - relation: prov:wasGeneratedBy
    path: /pipeline/ine_anda_scraper.md
    engine: python
    job: ine_anda_scraper.py
    repository: https://github.com/andres-chirinos/ine-data
  relations:
  - predicate: skos:broader
    path: /datasets/catalogo_anda_ine.md
  - predicate: skos:related
    path: /variables/estado_acceso.md
---

# estudios.csv

## Contexto y Alcance

Tabla maestra de los **121 estudios** publicados en el Archivo Nacional de Datos (ANDA) del INE Bolivia (`censos`, `encuestas`, `registros estadísticos`, `estadísticas agregadas` e `indicadores`).[^anda-ine] Cruza los metadatos DDI JSON y el sondeo de `/get-microdata` con las bitácoras públicas de descarga del portal web del INE.

## Contrato Técnico y Semántica

Siguiendo el principio *Contract-First DRY*, los tipos físicos, restricciones y clave primaria (`id`) de las **21 columnas** se declaran exclusivamente en [anda_estudios.schema.json](../datasets/anda_estudios.schema.json) y [datapackage.yaml](../datasets/datapackage.yaml).[^contrato-dp]

* **Semántica de accesibilidad:** consulte la variable [Estado de Acceso a Microdatos](../variables/estado_acceso.md), el vocabulario [Estados de Acceso ANDA](../classifications/estados_acceso_anda.md) y [Reglas de Clasificación de Acceso](../rules/acceso_microdatos_anda.md).
* **Distribución física en el repositorio:** `data/anda/estudios.csv` (121 filas, 482.435 bytes, UTF-8 LF).

## Consulta de Ejemplo

Ver el cómputo reproducible [Resumen de Estudios y Variables ANDA por Estado de Acceso](../computations/resumen_acceso_anda.md) y revisar las [limitaciones de emparejamiento y cobertura](../references/limitaciones.md) antes de automatizar solicitudes.

[^anda-ine]: API de búsqueda del catálogo ANDA INE (`anda.ine.gob.bo`).
[^contrato-dp]: Descriptor Frictionless `datasets/datapackage.yaml` y `anda_estudios.schema.json`.
