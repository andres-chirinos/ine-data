---
type: Classification
title: "Familias Temáticas de Cuadros Estadísticos del INE"
description: "Vocabulario controlado de las 15 familias temáticas en que se clasifican y normalizan los cuadros tabulares del portal ine.gob.bo."
resource: "/classifications/familias_tematicas.csv"
tags:
  - classification
  - familias
  - series-temporales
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
  - id: pipeline-familias
    resource: "/pipeline/ine_families.md"
    title: "Reglas de clasificación documental en ine_families.py"
x-odkn:
  labels:
    pref_label:
      es: "Familias temáticas de cuadros INE"
      en: "INE tabular statistical families"
    alt_label:
      es:
        - "Familias estadísticas INE Bolivia"
  metadata:
    - path: /classifications/datapackage.yaml
      sha256: 8bb777c691385549956232d26851bc5dfcb6eb7d119136d245d2d8a6432c55e5
      standard: datapackage/2.0
  contracts:
    - path: /classifications/classification.schema.json
      sha256: 42c6cf814c4fd918d4409445bb6760bb628230a9ee1c9959d199a371c47a8604
      standard: tableschema/2.0
  distributions:
    - path: /classifications/familias_tematicas.csv
      sha256: 1fed5b97b07e5b2fbbbbbae437cf9e6ef652248979d5016d34dc73939abf59a9
      byte_size: 1776
      media_type: text/csv
      format: csv
  lineage:
    - relation: prov:wasDerivedFrom
      path: /pipeline/ine_families.md
  relations:
    - predicate: skos:related
      path: /datasets/familias_documentos_ine.md
    - predicate: skos:related
      path: /variables/familia.md
---

# Familias Temáticas de Cuadros Estadísticos del INE

Lista controlada almacenada en [`familias_tematicas.csv`](familias_tematicas.csv) con los 15 códigos canónicos de familia temática producidos para [Familias de documentos tabulares del INE](../datasets/familias_documentos_ine.md).[^contrato-cls-dp]

La clasificación se deriva de las reglas heurísticas sobre `page_slug`, ruta y título de archivo definidas en [ine_families.py](../pipeline/ine_families.md) y vincula la variable [Familia Temática INE](../variables/familia.md).[^pipeline-familias]

[^contrato-cls-dp]: Paquete Frictionless de clasificaciones controladas del bundle.
[^pipeline-familias]: Reglas implementadas en la etapa 03 del pipeline (`ine_families.py`).
