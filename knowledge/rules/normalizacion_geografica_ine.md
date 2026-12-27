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
  at: "2026-12-27T05:57:00Z"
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

En los 15 paneles de [Familias de documentos tabulares del INE](../datasets/familias_documentos_ine.md), las desagregaciones geográficas aparecen embebidas dentro de la etiqueta jerárquica `serie` con tres convenciones coexistentes: nombres de los nueve departamentos (`Chuquisaca`, `La Paz`, `Cochabamba`, `Oruro`, `Potosí`, `Tarija`, `Santa Cruz`, `Beni`, `Pando`), nombres de ciudades capitales o áreas metropolitanas (`Sucre`, `El Alto`, `Conurbación La Paz`, `Región Metropolitana Kanata`, `Conurbación Santa Cruz`, `Trinidad`, `Cobija`) en cuadros de precios al consumidor (IPC) y empleo, y agregados multidepartamentales (`Eje Central`, `Resto de departamentos`, `Beni y Pando`, `Varios Departamentos`).[^familias-ine]

## Criterios de Correspondencia

1. **Códigos departamentales canónicos (`01`–`09`):** Toda agregación territorial entre paquetes debe utilizar los códigos de dos dígitos de la División Político-Administrativa de Bolivia (`datos-bo/ine-dpa`), conservando siempre el cero a la izquierda (`"01"`..`"09"`).[^dpa-oficial]
2. **Mapeo `N:1` de ciudades y áreas metropolitanas a su departamento:** Cuando se agrupa por departamento para vistas territoriales, `SUCRE` se asigna a `01` (Chuquisaca), `EL_ALTO` y `CONURBACION_LA_PAZ` a `02` (La Paz), `REGION_METROPOLITANA_KANATA` a `03` (Cochabamba), `CONURBACION_SANTA_CRUZ` a `07` (Santa Cruz), `TRINIDAD` a `08` (Beni) y `COBIJA` a `09` (Pando), según [Correspondencia Departamentos INE a INE-DPA](../crosswalks/ine_departamentos_a_ine_dpa.md). En el catálogo vigente esto cubre **9.222 series unidepartamentales** (`01`: 1.020, `02`: 1.594, `03`: 1.314, `04`: 826, `05`: 885, `06`: 856, `07`: 1.198, `08`: 799, `09`: 730).
3. **Cuarentena `1:0` de agregados multidepartamentales (sin atribución por primera coincidencia):** Las series que nombran simultáneamente dos o más departamentos —`EJE_CENTRAL` (`La Paz, Cochabamba y Santa Cruz`), `RESTO_DEPARTAMENTOS` (`Chuquisaca, Oruro, Potosí, Tarija, Beni y Pando`, incluida la etiqueta literal `Resto de Departamentos` en `turismo_servicios`) y `BENI_PANDO` (`Beni y Pando`)— así como la etiqueta literal `VARIOS_DEPARTAMENTOS` (`Varios Departamentos` en `medio_ambiente_clima`) se modelan explícitamente con cardinalidad `1:0` (`target_code` vacío, **141 series** en total: 137 con múltiples departamentos explícitos, 3 con `Resto de Departamentos` y 1 con `Varios Departamentos`) y **nunca** deben atribuirse a un único departamento por orden alfabético o numérico ni dividirse con pesos heurísticos. Deben preservarse por separado bajo la categoría `"Multidepartamental"`.
4. **Exclusión de topónimos hidrológicos (`Río Beni`):** En el cuadro `PROMEDIO DE CAUDALES, POR PUNTO DE CONTROL Y RÍO` (`medio_ambiente_clima`), el segmento `| Beni` designa al **Río Beni** (4 series en Cachuela Esperanza y Rurrenabaque, homólogas a `| Mamoré`, `| Pilcomayo`, `| Ichilo`, etc.) y **no** al departamento `08`. Toda regla de extracción debe excluir coincidencias con `PROMEDIO DE CAUDALES` antes de aplicar `\bBENI\b` para evitar falsos positivos territoriales.
5. **Exclusión de países y cuadros internacionales (`491` series):** Los cuadros comparativos internacionales —**263** series de `AMÉRICA LATINA Y EL CARIBE: ÍNDICE DE DESARROLLO HUMANO` (incluidas 6 de `Trinidad and Tobago`) y **228** series de `PRECIOS INTERNACIONALES ... (COMMODITIES)`— quedan explícitamente excluidos de la clasificación departamental boliviana; toda coincidencia léxica con `Trinidad` debe rechazar `Trinidad and Tobago` / `Trinidad y Tobago` para evitar falsos positivos hacia `08` (Beni).
6. **Prohibición de sumar índices urbanos sobre departamentales:** Las series de IPC de ciudades capitales y áreas metropolitanas (como `La Paz`, `El Alto`, `Conurbación La Paz` o `Región Metropolitana Kanata`) son índices o precios promedio independientes y no aditivos; la correspondencia `N:1` sirve para clasificación territorial y conteo de cobertura, nunca para sumar niveles de índice.

[^familias-ine]: Cobertura de series departamentales en `datasets/familias_documentos_ine.md`.
[^dpa-oficial]: Clasificación departamental oficial de Bolivia (`01` a `09`).
