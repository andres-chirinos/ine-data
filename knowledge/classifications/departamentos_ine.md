---
type: Classification
title: "Etiquetas Departamentales y Urbanas del INE Bolivia"
description: "Vocabulario controlado de las 13 etiquetas territoriales (nueve departamentos y cuatro ciudades capitales/conurbaciones) observadas en las series tabulares del INE Bolivia."
resource: "/classifications/departamentos_ine.csv"
tags:
  - classification
  - departamentos
  - bolivia
  - ine
  - "TLP:CLEAR"
status: draft
generated:
  by: "antigravity/odkn-v0.4"
  at: "2026-12-27T02:15:00Z"
sources:
  - id: contrato-cls-dp
    resource: "/classifications/datapackage.yaml"
    title: "Data Package de Clasificaciones del Bundle INE Bolivia"
  - id: familias-ine
    resource: "/datasets/familias_documentos_ine.md"
    title: "Familias de documentos tabulares del INE Bolivia"
x-odkn:
  labels:
    pref_label:
      es: "Etiquetas departamentales y urbanas INE"
      en: "INE Bolivia departmental and urban labels"
  metadata:
    - path: /classifications/datapackage.yaml
      sha256: ccc902e40c56551d2d86bafd2e22e1c3f0f0e9fc861c6a6af7932596cb9bda4c
      standard: datapackage/2.0
  contracts:
    - path: /classifications/classification.schema.json
      sha256: 42c6cf814c4fd918d4409445bb6760bb628230a9ee1c9959d199a371c47a8604
      standard: tableschema/2.0
  distributions:
    - path: /classifications/departamentos_ine.csv
      sha256: 99d8265518626bc0f52260ff021f089e9230ab294fb523a0768a06d34141c801
      byte_size: 1154
      media_type: text/csv
      format: csv
  lineage:
    - relation: prov:wasDerivedFrom
      path: /datasets/familias_documentos_ine.md
  relations:
    - predicate: skos:closeMatch
      ref: dpa:classifications/departamentos
    - predicate: skos:related
      path: /crosswalks/ine_departamentos_a_ine_dpa.md
---

# Etiquetas Departamentales y Urbanas del INE Bolivia

Lista controlada almacenada en [`departamentos_ine.csv`](departamentos_ine.csv) con las 13 etiquetas geográficas (nueve departamentos más `Sucre`, `El Alto`, `Trinidad` y `Cobija`) detectadas en 9.063 series territoriales de [Familias de documentos tabulares del INE](../datasets/familias_documentos_ine.md).[^contrato-cls-dp][^familias-ine]

Para armonizar estas etiquetas hacia los códigos departamentales oficiales de dos dígitos (`01`–`09`) de `datos-bo/ine-dpa`, consulte [Correspondencia Departamentos INE a INE-DPA](../crosswalks/ine_departamentos_a_ine_dpa.md) y [Normalización Geográfica](../rules/normalizacion_geografica_ine.md).

[^contrato-cls-dp]: Paquete Frictionless de clasificaciones controladas del bundle.
[^familias-ine]: Series departamentales y urbanas en `datasets/familias_documentos_ine.md`.
