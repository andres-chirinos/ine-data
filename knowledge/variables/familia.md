---
type: Variable
title: "Familia Temática INE (`familia`)"
description: "Definición semántica Contract-First del campo familia que agrupa los documentos tabulares y series normalizadas del INE Bolivia."
resource: "/datasets/datapackage.yaml#familias_catalogo/familia"
tags:
  - variable
  - familias
  - clasificacion
  - ine
  - "TLP:CLEAR"
status: draft
generated:
  by: "antigravity/odkn-v0.4"
  at: "2026-12-13T04:20:00Z"
sources:
  - id: contrato-dp
    resource: "/datasets/datapackage.yaml"
    title: "Data Package Frictionless v2.0 del bundle INE Bolivia"
  - id: cls-familias
    resource: "/classifications/familias_tematicas.md"
    title: "Clasificación de Familias Temáticas de Cuadros Estadísticos del INE"
x-odkn:
  labels:
    pref_label:
      es: "Familia temática estadística INE"
      en: "INE thematic statistical family"
  relations:
    - predicate: dct:conformsTo
      path: /classifications/familias_tematicas.md
    - predicate: skos:exactMatch
      path: /classifications/familias_tematicas.md
    - predicate: skos:related
      path: /datasets/familias_documentos_ine.md
---

# Familia Temática INE (`familia`)

Identifica el dominio estadístico asignado a cada archivo descargado del portal WordPress/Nextcloud del INE en [familias_catalogo.csv](../resources/familias_catalogo.md) y en los 15 paneles de [Familias de documentos tabulares del INE](../datasets/familias_documentos_ine.md).[^contrato-dp]

Los 15 códigos válidos se gobiernan en [Familias Temáticas de Cuadros Estadísticos del INE](../classifications/familias_tematicas.md).[^cls-familias] En `familias_catalogo.csv`, el valor queda vacío únicamente para formularios administrativos excluidos (`es_formulario = si`).

[^contrato-dp]: Contrato Frictionless `datasets/datapackage.yaml` y `familias_catalogo.schema.json`.
[^cls-familias]: Lista controlada `classifications/familias_tematicas.csv`.
