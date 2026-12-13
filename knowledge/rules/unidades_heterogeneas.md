---
type: Rule
title: "Regla de Unidades Heterogéneas en Paneles Tabulares"
description: "Regla metodológica obligatoria que prohíbe agregar valores entre distintas series de una familia INE sin verificar previamente su unidad de medida."
tags:
  - rule
  - calidad-datos
  - unidades
  - series-temporales
  - "TLP:CLEAR"
status: draft
generated:
  by: "antigravity/odkn-v0.4"
  at: "2026-12-13T04:20:00Z"
sources:
  - id: limitaciones-ine
    resource: "/references/limitaciones.md"
    title: "Limitaciones, sesgos y advertencias de uso"
  - id: glosario-ine
    resource: "/references/glosario.md"
    title: "Glosario estadístico e institucional del INE"
x-odkn:
  labels:
    pref_label:
      es: "Regla de unidades heterogéneas en paneles INE"
      en: "Heterogeneous units rule for INE tabular panels"
  relations:
    - predicate: skos:related
      path: /datasets/familias_documentos_ine.md
    - predicate: skos:related
      path: /variables/serie_id.md
---

# Regla de Unidades Heterogéneas en Paneles Tabulares

Los 15 paneles normalizados de [Familias de documentos tabulares del INE](../datasets/familias_documentos_ine.md) combinan cuadros heterogéneos donde coexisten índices, tasas de variación porcentual, volúmenes físicos y montos monetarios. Además, no todas las hojas de cálculo del INE declaran explícitamente la unidad en el título o subtítulo, por lo que `unidad` puede quedar vacía o tomar un valor por defecto de la familia.[^limitaciones-ine]

## Reglas Obligatorias de Consumo

1. **Nunca agregue `valor` a través de múltiples `serie_id` sin filtrar o agrupar por `unidad` verificada.**
2. **Contraste siempre con `series.csv` y `catalogo_series.csv`:** inspeccione la etiqueta jerárquica `serie`, la columna `unidad` y el libro origen (`archivo`, `hoja`) antes de combinar series de una misma familia.[^limitaciones-ine]
3. **Respete la convención temporal de `fecha`:** los datos mensuales usan el primer día del mes y los trimestrales el último día del trimestre (`03-31`, `06-30`, `09-30`, `12-31`), por lo que no deben mezclarse frecuencias distintas en una misma agregación sin remuestreo explícito.[^glosario-ine]

[^limitaciones-ine]: Limitación #6 sobre unidades heterogéneas en `references/limitaciones.md`.
[^glosario-ine]: Convenciones de fechas normalizadas en `references/glosario.md`.
