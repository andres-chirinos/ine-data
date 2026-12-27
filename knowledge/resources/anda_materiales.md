---
type: Tabular Resource
title: materiales_relacionados.csv — documentos asociados en ANDA
description: Inventario de 805 cuestionarios, documentos técnicos, reportes y archivos descargables asociados a los 121 estudios de ANDA del INE.
resource: https://raw.githubusercontent.com/andres-chirinos/ine-data/main/data/anda/materiales_relacionados.csv
tags:
- csv
- anda
- cuestionarios
- documentacion-tecnica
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
  resource: https://anda.ine.gob.bo/index.php/catalog
  title: Fichas de materiales relacionados en ANDA INE
  author: org:ine-bolivia
  last_modified: '2026-11-18T00:00:00Z'
- id: contrato-dp
  resource: /datasets/datapackage.yaml
  title: Data Package Frictionless v2.0 del bundle INE Bolivia
x-odkn:
  labels:
    pref_label:
      es: materiales_relacionados.csv — materiales ANDA INE
      en: materiales_relacionados.csv — INE ANDA related materials
  metadata:
  - path: /datasets/datapackage.yaml
    sha256: 5564328eb6fdc95d379741045eb88cdf7e426e7bf8e005b110b0d242d88d690b
    standard: datapackage/2.0
    format: yaml
  contracts:
  - path: /datasets/anda_materiales.schema.json
    sha256: 2f66ff28246e0fce90d394bc9a35e9f3657a913411b8bd43b1b7eccb6d214ed0
    standard: tableschema/2.0
    format: json
  distributions:
  - ref: https://raw.githubusercontent.com/andres-chirinos/ine-data/main/data/anda/materiales_relacionados.csv
    sha256: f28ab6c4f393c866e68e03d052eda987e67e04b4343fb45dcf7b2ed32b111656
    byte_size: 178363
    media_type: text/csv
    format: csv
  lineage:
  - relation: prov:wasDerivedFrom
    ref: https://anda.ine.gob.bo/index.php/catalog
  - relation: prov:wasGeneratedBy
    path: /pipeline/ine_anda_scraper.md
    engine: python
    job: ine_anda_scraper.py
    repository: https://github.com/andres-chirinos/ine-data
  relations:
  - predicate: skos:broader
    path: /datasets/catalogo_anda_ine.md
  - predicate: skos:related
    path: /resources/anda_estudios.md
---

# materiales_relacionados.csv

## Contexto y Alcance

Reúne los **805 recursos complementarios** enlazados en las pestañas `/related-materials` de los 121 estudios de ANDA: documentación técnica (429), otros materiales (224), cuestionarios (92) y reportes (60).[^anda-ine] Predominan documentos PDF (665), archivos comprimidos ZIP/RAR (96) y hojas de cálculo XLSX/XLS (35). Todos cuentan con `download_url` directo sin necesidad de autenticación para acceder a metadatos y formularios censales o muestrales.

## Contrato Técnico y Semántica

El esquema físico de las **9 columnas** y la clave primaria compuesta (`study_id`, `material_id`) se declaran exclusivamente en [anda_materiales.schema.json](../datasets/anda_materiales.schema.json) y [datapackage.yaml](../datasets/datapackage.yaml).[^contrato-dp]

* **Relación con estudios:** `study_id` enlaza directamente con `id` en [estudios.csv](anda_estudios.md).
* **Distribución física en el repositorio:** `data/anda/materiales_relacionados.csv` (805 filas, 178.363 bytes, UTF-8 LF).
* Contexto metodológico en [limitaciones](../references/limitaciones.md).

[^anda-ine]: Pestañas `/related-materials` del catálogo ANDA INE.
[^contrato-dp]: Descriptor Frictionless `datasets/datapackage.yaml` y `anda_materiales.schema.json`.
