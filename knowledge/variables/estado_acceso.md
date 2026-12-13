---
type: Variable
title: "Estado de Acceso a Microdatos (`estado_acceso`)"
description: "Definición semántica Contract-First del campo estado_acceso en estudios.csv vinculada a la clasificación controlada de accesibilidad ANDA."
resource: "/datasets/datapackage.yaml#anda_estudios/estado_acceso"
tags:
  - variable
  - anda
  - microdatos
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
  - id: cls-acceso
    resource: "/classifications/estados_acceso_anda.md"
    title: "Clasificación de Estados de Acceso a Microdatos en ANDA INE"
x-odkn:
  labels:
    pref_label:
      es: "Estado de acceso a microdatos ANDA"
      en: "ANDA microdata access state"
  relations:
    - predicate: dct:conformsTo
      path: /classifications/estados_acceso_anda.md
    - predicate: skos:exactMatch
      path: /classifications/estados_acceso_anda.md
    - predicate: skos:related
      path: /rules/acceso_microdatos_anda.md
---

# Estado de Acceso a Microdatos (`estado_acceso`)

Clasifica la ruta operativa para obtener los microdatos de cada estudio del [Catálogo ANDA del INE](../datasets/catalogo_anda_ine.md) en una de las cinco categorías controladas de [Estados de Acceso a Microdatos en ANDA INE](../classifications/estados_acceso_anda.md).[^contrato-dp][^cls-acceso]

La restricción física de dominio vive exclusivamente en `datasets/anda_estudios.schema.json`. Para la lógica de asignación a partir de `form_model`, las bitácoras `wp-integrate` y el sondeo de `/get-microdata`, consulte [Reglas de Clasificación de Acceso a Microdatos ANDA](../rules/acceso_microdatos_anda.md).

[^contrato-dp]: Contrato Frictionless `datasets/datapackage.yaml` y `anda_estudios.schema.json`.
[^cls-acceso]: Lista controlada `classifications/estados_acceso_anda.csv`.
