---
type: Rule
title: "Normalización Geográfica de Etiquetas INE hacia INE-DPA"
description: "Regla metodológica que documenta la correspondencia entre etiquetas departamentales y ciudades capitales en cuadros del INE y los códigos departamentales oficiales de dos dígitos (01–09)."
tags:
  - rule
  - geografia
  - departamentos
  - bolivia
  - "TLP:CLEAR"
status: draft
generated:
  by: "antigravity/odkn-v0.4"
  at: "2026-12-27T02:15:00Z"
sources:
  - id: familias-ine
    resource: "/datasets/familias_documentos_ine.md"
    title: "Familias de documentos tabulares del INE Bolivia"
  - id: dpa-oficial
    resource: "https://datos.bo/bundles/ine-dpa/"
    title: "División Político-Administrativa de Bolivia (datos-bo/ine-dpa)"
x-odkn:
  labels:
    pref_label:
      es: "Normalización geográfica INE hacia INE-DPA"
      en: "INE geographic label normalization to INE-DPA"
  relations:
    - predicate: skos:related
      path: /classifications/departamentos_ine.md
    - predicate: skos:related
      path: /crosswalks/ine_departamentos_a_ine_dpa.md
    - predicate: dct:conformsTo
      ref: dpa:classifications/departamentos
---

# Normalización Geográfica de Etiquetas INE hacia INE-DPA

En los 15 paneles de [Familias de documentos tabulares del INE](../datasets/familias_documentos_ine.md), las desagregaciones geográficas aparecen embebidas dentro de la etiqueta jerárquica `serie` con dos convenciones coexistentes: nombres de los nueve departamentos (`Chuquisaca`, `La Paz`, `Cochabamba`, `Oruro`, `Potosí`, `Tarija`, `Santa Cruz`, `Beni`, `Pando`) y nombres de ciudades capitales o conurbaciones urbanas (`Sucre`, `El Alto`, `Trinidad`, `Cobija`) en cuadros de precios al consumidor (IPC) y empleo.[^familias-ine]

## Criterios de Correspondencia

1. **Códigos departamentales canónicos (`01`–`09`):** Toda agregación territorial entre paquetes debe utilizar los códigos de dos dígitos de la División Político-Administrativa de Bolivia (`datos-bo/ine-dpa`), conservando siempre el cero a la izquierda (`"01"`..`"09"`).[^dpa-oficial]
2. **Mapeo `N:1` de ciudades a su departamento:** Cuando se agrupa por departamento para vistas territoriales, `SUCRE` se asigna a `01` (Chuquisaca), `EL_ALTO` a `02` (La Paz), `TRINIDAD` a `08` (Beni) y `COBIJA` a `09` (Pando), según [Correspondencia Departamentos INE a INE-DPA](../crosswalks/ine_departamentos_a_ine_dpa.md).
3. **Prohibición de sumar índices urbanos sobre departamentales:** Las series de IPC de ciudades capitales (como `La Paz` y `El Alto`) son índices independientes y no aditivos; la correspondencia `N:1` sirve para clasificación territorial y conteo de cobertura, nunca para sumar niveles de índice.

[^familias-ine]: Cobertura de series departamentales en `datasets/familias_documentos_ine.md`.
[^dpa-oficial]: Clasificación departamental oficial de Bolivia (`01` a `09`).
