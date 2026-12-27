---
type: Attested Computation
title: "Cobertura de Series y Observaciones por Familia INE"
description: "Consulta DuckDB reproducible para calcular cantidad de series, observaciones totales y ventana temporal por familia temática sobre catalogo_series.csv."
runtime: duckdb
parameters:
  - name: catalogo_series_path
    type: string
    required: true
tags:
  - computation
  - duckdb
  - familias
  - series-temporales
  - "TLP:CLEAR"
status: draft
generated:
  by: "antigravity/odkn-v0.4"
  at: "2026-12-27T02:15:00Z"
sources:
  - id: familias-ine
    resource: "/datasets/familias_documentos_ine.md"
    title: "Familias de documentos tabulares del INE Bolivia"
  - id: regla-unidades
    resource: "/rules/unidades_heterogeneas.md"
    title: "Regla de Unidades Heterogéneas en Paneles Tabulares"
x-odkn:
  labels:
    pref_label:
      es: "Cobertura de series por familia INE"
      en: "Series and observation coverage by INE family"
  lineage:
    - relation: prov:used
      path: /datasets/familias_documentos_ine.md
  relations:
    - predicate: skos:related
      path: /classifications/familias_tematicas.md
    - predicate: skos:related
      path: /rules/unidades_heterogeneas.md
---

# Cobertura de Series y Observaciones por Familia INE

Resume la cantidad de series únicas, observaciones acumuladas y rango temporal por cada una de las 15 familias temáticas en [Familias de documentos tabulares del INE](../datasets/familias_documentos_ine.md).[^familias-ine] Respeta [Regla de Unidades Heterogéneas](../rules/unidades_heterogeneas.md) al contabilizar únicamente volúmenes de series y observaciones sin sumar valores heterogéneos.[^regla-unidades]

# Computation

```sql
SELECT
  familia,
  COUNT(*) AS series,
  SUM(CAST(n_observaciones AS BIGINT)) AS observaciones,
  MIN(NULLIF(primera_fecha, '')) AS primera_fecha,
  MAX(NULLIF(ultima_fecha, '')) AS ultima_fecha
FROM read_csv(:catalogo_series_path, header = true, all_varchar = true)
GROUP BY familia
ORDER BY observaciones DESC;
```

[^familias-ine]: Consulta base publicada en `datasets/familias_documentos_ine.md` e `index.md`.
[^regla-unidades]: Salvaguarda contra agregación de valores con unidades incompatibles.
