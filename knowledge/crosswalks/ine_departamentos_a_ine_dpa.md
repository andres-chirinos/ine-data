---
type: Crosswalk
title: "Correspondencia Departamentos INE a INE-DPA (01–09)"
description: "Tabla de correspondencia XKOS que mapea las 20 etiquetas territoriales del INE (9 departamentos, 7 ciudades/áreas metropolitanas N:1 y 4 agregados multidepartamentales 1:0) hacia los códigos oficiales de dos dígitos de datos-bo/ine-dpa."
resource: "/crosswalks/ine_departamentos_a_ine_dpa.csv"
tags:
  - crosswalk
  - xkos
  - departamentos
  - bolivia
  - "TLP:CLEAR"
status: draft
generated:
  by: "antigravity/odkn-v0.4"
  at: "2026-12-27T05:57:00Z"
sources:
  - id: contrato-cw-dp
    resource: "/crosswalks/datapackage.yaml"
    title: "Data Package de Crosswalks del Bundle INE Bolivia"
  - id: regla-geo
    resource: "/rules/normalizacion_geografica_ine.md"
    title: "Normalización Geográfica de Etiquetas INE hacia INE-DPA"
x-odkn:
  labels:
    pref_label:
      es: "Correspondencia departamentos INE a INE-DPA"
      en: "INE Bolivia departmental labels to INE-DPA crosswalk"
  metadata:
    - path: /crosswalks/datapackage.yaml
      sha256: c22a16ca5e8a6cdc26652c9feb62dcb8e07e06f103c0a70db45a763cec87dda9
      standard: datapackage/2.0
  contracts:
    - path: /crosswalks/crosswalk.schema.json
      sha256: 804f8b698f5feac6704acd0658e4c37cf52eaa61bd3b05306a6728f085535013
      standard: tableschema/2.0
  distributions:
    - path: /crosswalks/ine_departamentos_a_ine_dpa.csv
      sha256: 3d4f4cf3c778c1fdf5e2262171a52bd03feb23d9c4ac4a2c37ec73fbedbc71cf
      byte_size: 1479
      media_type: text/csv
      format: csv
  lineage:
    - relation: prov:used
      path: /classifications/departamentos_ine.md
    - relation: prov:used
      ref: dpa:classifications/departamentos
  relations:
    - predicate: skos:related
      path: /rules/normalizacion_geografica_ine.md
    - predicate: skos:related
      path: /datasets/familias_documentos_ine.md
---

# Correspondencia Departamentos INE a INE-DPA (01–09)

Tabla de correspondencia (`source -> target`) almacenada en [`ine_departamentos_a_ine_dpa.csv`](ine_departamentos_a_ine_dpa.csv) que vincula las 20 etiquetas de [Etiquetas Departamentales y Urbanas del INE](../classifications/departamentos_ine.md) con los códigos departamentales oficiales (`01` a `09`) del paquete hermano `datos-bo/ine-dpa`.[^contrato-cw-dp]

Las correspondencias `1:1` cubren los tres departamentos sin etiqueta urbana o metropolitana separada (`ORURO`, `POTOSI`, `TARIJA`); las correspondencias `N:1` vinculan `SUCRE` (`01`), `EL_ALTO` y `CONURBACION_LA_PAZ` (`02`), `REGION_METROPOLITANA_KANATA` (`03`), `CONURBACION_SANTA_CRUZ` (`07`), `TRINIDAD` (`08`) y `COBIJA` (`09`) con sus respectivos departamentos; y las entradas `1:0` (`EJE_CENTRAL`, `RESTO_DEPARTAMENTOS`, `BENI_PANDO` y `VARIOS_DEPARTAMENTOS`) ponen en cuarentena los agregados multidepartamentales sin asignarlos a un único código DPA, según las salvaguardas de [Normalización Geográfica](../rules/normalizacion_geografica_ine.md).[^regla-geo]

[^contrato-cw-dp]: Paquete Frictionless de tablas de correspondencia en `crosswalks/datapackage.yaml`.
[^regla-geo]: Regla metodológica de correspondencia `N:1`, cuarentena `1:0` y no aditividad de índices urbanos.
