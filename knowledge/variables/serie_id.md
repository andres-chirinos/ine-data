---
type: Variable
title: "Identificador de Serie Temporal (`serie_id`)"
description: "Definición semántica Contract-First del identificador estable serie_id en los 15 paneles tidy y el catálogo consolidado de series del INE."
resource: "/datasets/datapackage.yaml#familia_datos/serie_id"
tags:
  - variable
  - series-temporales
  - tidy-data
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
  - id: glosario-ine
    resource: "/references/glosario.md"
    title: "Glosario estadístico e institucional del INE"
x-odkn:
  labels:
    pref_label:
      es: "Identificador de serie temporal INE"
      en: "INE time-series identifier"
  relations:
    - predicate: skos:related
      path: /datasets/familias_documentos_ine.md
    - predicate: skos:related
      path: /rules/unidades_heterogeneas.md
---

# Identificador de Serie Temporal (`serie_id`)

Clave determinística que identifica de forma única cada serie extraída en los paneles `datos.csv` / `datos.parquet` y consolidada en `catalogo_series.csv`.[^contrato-dp]

Combina el código de familia en mayúsculas con el slug normalizado de la etiqueta jerárquica del cuadro origen (`FAMILIA__SLUG_SERIE`), y junto con la clave temporal permite deduplicar publicaciones sucesivas conservando la más reciente (`keep="last"`).[^glosario-ine]

## Advertencia de Agregación

Distintas series dentro de una misma familia pueden expresarse en unidades incompatibles (índices, porcentajes, montos, cabezas, toneladas o unidad vacía). Antes de sumar o promediar valores entre distintos `serie_id`, consulte [Regla de Unidades Heterogéneas en Paneles Tabulares](../rules/unidades_heterogeneas.md).

[^contrato-dp]: Contrato Frictionless `datasets/datapackage.yaml` y `familia_datos.schema.json`.
[^glosario-ine]: Convenciones de identificador de serie en `references/glosario.md`.
