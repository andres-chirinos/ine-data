---
type: Attested Computation
title: "Resumen de Estudios y Variables ANDA por Estado de Acceso"
description: "Consulta DuckDB reproducible para cuantificar estudios y variables DDI documentadas según la clasificación oficial de acceso a microdatos ANDA."
runtime: duckdb
parameters:
  - name: estudios_csv_path
    type: string
    required: true
tags:
  - computation
  - duckdb
  - anda
  - microdatos
  - "TLP:CLEAR"
status: draft
generated:
  by: "antigravity/odkn-v0.4"
  at: "2026-12-27T02:15:00Z"
sources:
  - id: recurso-estudios
    resource: "/resources/anda_estudios.md"
    title: "estudios.csv — catálogo de estudios ANDA del INE"
  - id: regla-acceso
    resource: "/rules/acceso_microdatos_anda.md"
    title: "Reglas de Clasificación de Acceso a Microdatos ANDA"
x-odkn:
  labels:
    pref_label:
      es: "Resumen de estudios ANDA por estado de acceso"
      en: "ANDA studies and DDI variables by access state"
  lineage:
    - relation: prov:used
      path: /datasets/catalogo_anda_ine.md
  relations:
    - predicate: skos:related
      path: /classifications/estados_acceso_anda.md
    - predicate: skos:related
      path: /variables/estado_acceso.md
---

# Resumen de Estudios y Variables ANDA por Estado de Acceso

Agrega el número de estudios y variables DDI documentadas por categoría de [Estados de Acceso a Microdatos en ANDA INE](../classifications/estados_acceso_anda.md) a partir de [estudios.csv](../resources/anda_estudios.md),[^recurso-estudios] siguiendo los criterios de [Reglas de Clasificación de Acceso a Microdatos ANDA](../rules/acceso_microdatos_anda.md).[^regla-acceso]

# Computation

```sql
SELECT
  estado_acceso,
  COUNT(*) AS estudios,
  SUM(CAST(NULLIF(n_variables, '') AS BIGINT)) AS variables,
  SUM(CAST(NULLIF(n_materiales, '') AS BIGINT)) AS materiales
FROM read_csv(:estudios_csv_path, header = true, all_varchar = true)
GROUP BY estado_acceso
ORDER BY estudios DESC;
```

[^recurso-estudios]: Consulta de referencia documentada en `resources/anda_estudios.md`.
[^regla-acceso]: Reglas de clasificación de acceso en `rules/acceso_microdatos_anda.md`.
