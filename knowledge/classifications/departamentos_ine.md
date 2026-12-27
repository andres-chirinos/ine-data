---
type: Classification
title: "Etiquetas Departamentales y Urbanas del INE Bolivia"
description: "Vocabulario controlado de 20 etiquetas territoriales (nueve departamentos, siete ciudades/áreas metropolitanas y cuatro agregados multidepartamentales 1:0) observadas en las series tabulares del INE Bolivia."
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
  at: "2026-12-27T05:57:00Z"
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
      sha256: f11f16805d36d43575f5035f8e3e8a8ec5b2fe18cdd207ec91f2493c47ea9eef
      byte_size: 2635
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

Lista controlada almacenada en [`departamentos_ine.csv`](departamentos_ine.csv) con las 20 etiquetas geográficas observadas en [Familias de documentos tabulares del INE](../datasets/familias_documentos_ine.md): nueve departamentos, siete ciudades/áreas metropolitanas (`Sucre`, `El Alto`, `Conurbación La Paz`, `Región Metropolitana Kanata`, `Conurbación Santa Cruz`, `Trinidad` y `Cobija`) detectadas en **9.222 series unidepartamentales** (excluyendo 4 estaciones hidrológicas del `Río Beni` en `PROMEDIO DE CAUDALES`), y cuatro agregados multidepartamentales (`Eje Central`, `Resto de departamentos`, `Beni y Pando` y `Varios Departamentos`) presentes en **141 series multidepartamentales** (137 con listas explícitas de departamentos, 3 con etiqueta literal `Resto de Departamentos` en `turismo_servicios` y 1 con etiqueta literal `Varios Departamentos` en `medio_ambiente_clima`), excluyendo explícitamente **491** series de cuadros internacionales (**263** del cuadro IDH de América Latina y el Caribe —incluidas 6 de `Trinidad and Tobago`— y **228** de precios internacionales de `commodities`).[^contrato-cls-dp][^familias-ine]

Para armonizar estas etiquetas hacia los códigos departamentales oficiales de dos dígitos (`01`–`09`) de `datos-bo/ine-dpa` y consultar las salvaguardas `N:1` y `1:0`, consulte [Correspondencia Departamentos INE a INE-DPA](../crosswalks/ine_departamentos_a_ine_dpa.md) y [Normalización Geográfica](../rules/normalizacion_geografica_ine.md).

[^contrato-cls-dp]: Paquete Frictionless de clasificaciones controladas del bundle.
[^familias-ine]: Series departamentales, urbanas y multidepartamentales en `datasets/familias_documentos_ine.md`.
