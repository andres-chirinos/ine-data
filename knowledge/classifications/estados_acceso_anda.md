---
type: Classification
title: "Estados de Acceso a Microdatos en ANDA INE"
description: "Vocabulario controlado de cinco categorías que clasifica la accesibilidad a microdatos de los 121 estudios del catálogo ANDA del INE Bolivia."
resource: "/classifications/estados_acceso_anda.csv"
tags:
  - classification
  - anda
  - microdatos
  - ine
  - "TLP:CLEAR"
status: draft
generated:
  by: "antigravity/odkn-v0.4"
  at: "2026-12-13T04:20:00Z"
sources:
  - id: contrato-cls-dp
    resource: "/classifications/datapackage.yaml"
    title: "Data Package de Clasificaciones del Bundle INE Bolivia"
  - id: scraper-anda
    resource: "/pipeline/ine_anda_scraper.md"
    title: "Reglas de clasificación de acceso en ine_anda_scraper.py"
x-odkn:
  labels:
    pref_label:
      es: "Estados de acceso a microdatos ANDA"
      en: "ANDA microdata access states"
    alt_label:
      es:
        - "Categorías de acceso ANDA"
        - "Accesibilidad de microdatos INE"
  metadata:
    - path: /classifications/datapackage.yaml
      sha256: 8bb777c691385549956232d26851bc5dfcb6eb7d119136d245d2d8a6432c55e5
      standard: datapackage/2.0
  contracts:
    - path: /classifications/classification.schema.json
      sha256: 42c6cf814c4fd918d4409445bb6760bb628230a9ee1c9959d199a371c47a8604
      standard: tableschema/2.0
  distributions:
    - path: /classifications/estados_acceso_anda.csv
      sha256: dac21ab18d3f11903054114fee26980640c87d413e411d510da8176dfefba2b9
      byte_size: 941
      media_type: text/csv
      format: csv
  lineage:
    - relation: prov:wasDerivedFrom
      path: /pipeline/ine_anda_scraper.md
  relations:
    - predicate: skos:related
      path: /datasets/catalogo_anda_ine.md
    - predicate: skos:related
      path: /variables/estado_acceso.md
---

# Estados de Acceso a Microdatos en ANDA INE

Lista controlada almacenada en [`estados_acceso_anda.csv`](estados_acceso_anda.csv) que tipifica el estado operativo de acceso de los 121 estudios del [Catálogo ANDA del INE](../datasets/catalogo_anda_ine.md) en dos grupos principales (`libre` y `pedible`).[^contrato-cls-dp]

Los criterios determinísticos de asignación a partir de `form_model`, las bitácoras `wp-integrate` y el sondeo HTTP de `/get-microdata` se documentan en [ine_anda_scraper.py](../pipeline/ine_anda_scraper.md) y en la regla [Reglas de Clasificación de Acceso a Microdatos ANDA](../rules/acceso_microdatos_anda.md).[^scraper-anda]

[^contrato-cls-dp]: Paquete Frictionless de clasificaciones controladas del bundle.
[^scraper-anda]: Reglas implementadas en la etapa 01 del pipeline (`ine_anda_scraper.py`).
