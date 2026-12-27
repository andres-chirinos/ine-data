---
type: Tabular Resource
title: catalogo_wp.csv — enlaces documentales del portal WordPress INE
description: Inventario completo de 2.378 enlaces a documentos Nextcloud y WP File Download descubiertos al rastrear 463 páginas y 200 entradas del portal web del INE.
resource: https://raw.githubusercontent.com/andres-chirinos/ine-data/main/data/documentos/catalogo_wp.csv
tags:
- csv
- wordpress
- nextcloud
- inventario
- ine
- "TLP:CLEAR"
generated:
  by: process:ine_wp_scraper.py/1.0
  at: '2026-11-18T19:44:21Z'
verified:
- by: process:ine_wp_scraper.py/1.0
  at: '2026-11-18T19:44:21Z'
status: stable
stale_after: '2027-06-30T00:00:00Z'
sources:
- id: portal-ine
  resource: https://www.ine.gob.bo/wp-json/wp/v2
  title: WordPress REST API del INE Bolivia
  author: org:ine-bolivia
  last_modified: '2026-11-18T00:00:00Z'
- id: contrato-dp
  resource: /datasets/datapackage.yaml
  title: Data Package Frictionless v2.0 del bundle INE Bolivia
x-odkn:
  labels:
    pref_label:
      es: catalogo_wp.csv — enlaces WordPress INE
      en: catalogo_wp.csv — INE WordPress document links
  metadata:
  - path: /datasets/datapackage.yaml
    sha256: 5564328eb6fdc95d379741045eb88cdf7e426e7bf8e005b110b0d242d88d690b
    standard: datapackage/2.0
    format: yaml
  contracts:
  - path: /datasets/wp_catalogo.schema.json
    sha256: 449a94a9ca57cc26610e302c97e60bf01984b39062a07879a0de1604029d456f
    standard: tableschema/2.0
    format: json
  distributions:
  - ref: https://raw.githubusercontent.com/andres-chirinos/ine-data/main/data/documentos/catalogo_wp.csv
    sha256: 8f3ff700c308f874677b70f3568fe6e0fd4aa62c4ea623780d8b0a50082f7145
    byte_size: 840970
    media_type: text/csv
    format: csv
  lineage:
  - relation: prov:wasDerivedFrom
    ref: https://www.ine.gob.bo/wp-json/wp/v2
  - relation: prov:wasGeneratedBy
    path: /pipeline/ine_wp_scraper.md
    engine: python
    job: ine_wp_scraper.py
    repository: https://github.com/andres-chirinos/ine-data
  relations:
  - predicate: skos:broader
    path: /datasets/familias_documentos_ine.md
  - predicate: skos:related
    path: /api/ine_wordpress_api.md
---

# catalogo_wp.csv

## Contexto y Alcance

Resultado completo del rastreo de contenido publicado en `www.ine.gob.bo` mediante la WordPress REST API v2.[^portal-ine] Registra **2.378 enlaces** (**2.273 URLs únicas**) distribuidos en **229 `page_slug` temáticos**: 1.734 enlaces hacia compartidos de Nextcloud (`nube.ine.gob.bo`) y 644 enlaces de WP File Download (`/index.php/descarga/...`). Sirve como universo candidato del cual se seleccionaron en round-robin los 120 archivos tabulares del manifiesto.

## Contrato Técnico y Semántica

El esquema físico de las **10 columnas** se declara exclusivamente en [wp_catalogo.schema.json](../datasets/wp_catalogo.schema.json) y [datapackage.yaml](../datasets/datapackage.yaml).[^contrato-dp]

* **Distribución física en el repositorio:** `data/documentos/catalogo_wp.csv` (2.378 filas, 840.970 bytes, UTF-8 LF).
* Detalle de sesgos de rastreo en [limitaciones](../references/limitaciones.md).

[^portal-ine]: WordPress REST API v2 de `www.ine.gob.bo`.
[^contrato-dp]: Descriptor Frictionless `datasets/datapackage.yaml` y `wp_catalogo.schema.json`.
