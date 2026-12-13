---
type: Tabular Resource
title: catalogo_wp.csv — enlaces documentales del portal WordPress INE
description: Inventario completo de 2.378 enlaces a documentos Nextcloud y WP File Download descubiertos al rastrear 463 páginas y 200 entradas del portal web del INE.
resource: /data/documentos/catalogo_wp.csv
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
    sha256: e8eaf38d249b0c383cfa4f21fd005778330a04092eaa1407378da4c337d0af65
    standard: datapackage/2.0
    format: yaml
  contracts:
  - path: /datasets/wp_catalogo.schema.json
    sha256: 449a94a9ca57cc26610e302c97e60bf01984b39062a07879a0de1604029d456f
    standard: tableschema/2.0
    format: json
  distributions:
  - path: /data/documentos/catalogo_wp.csv
    sha256: de17da2e9aced540be6b73989f870669f05ef39abca6f67d26c8d40a0d7f73ad
    byte_size: 843349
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

## Description & Domain Context

Resultado completo del rastreo de contenido publicado en `www.ine.gob.bo` mediante la WordPress REST API v2.[^portal-ine] Registra **2.378 enlaces** (**2.273 URLs únicas**) distribuidos en **229 `page_slug` temáticos**: 1.734 enlaces hacia compartidos de Nextcloud (`nube.ine.gob.bo`) y 644 enlaces de WP File Download (`/index.php/descarga/...`). Sirve como universo candidato del cual se seleccionaron en round-robin los 120 archivos tabulares del manifiesto; su contrato físico reside en [wp_catalogo.schema.json](../datasets/wp_catalogo.schema.json).[^contrato-dp]

* **Filas:** 2.378
* **Columnas:** 10
* **Tamaño:** 843.349 bytes
* **SHA-256:** `sha256:de17da2e9aced540be6b73989f870669f05ef39abca6f67d26c8d40a0d7f73ad`

## Data Dictionary & Semantic Anchors

| Columna | Tipo | Descripción |
| :--- | :--- | :--- |
| `url` | string | URL normalizada del recurso (para Nextcloud termina en `/download`). |
| `origen_tipo` | string | Tipo de origen (`nextcloud` o `wp_file_download`). |
| `page_id` | integer | Identificador numérico de la página o entrada WordPress. |
| `page_slug` | string | Slug de la página o entrada donde aparece el enlace. |
| `page_title` | string | Título limpio de la página o entrada. |
| `page_url` | string | URL pública de la página o entrada origen. |
| `link_text` | string | Texto visible del enlace en HTML. |
| `categoria_slug` | string | Categoría WP File Download cuando aplica. |
| `filename_hint` | string | Nombre de archivo inferido de la URL (vacío en Nextcloud sin extensión en ruta). |
| `extension_hint` | string | Extensión inferida de `filename_hint` (`.pdf`, `.xlsx`, `.xls`, `.doc`, `.docx`, `.3gp`). |

## Operational Interaction & Example Queries

```sql
-- Páginas temáticas con mayor cantidad de enlaces Nextcloud o WP File Download
SELECT page_slug, origen_tipo, count(*) AS enlaces
FROM read_csv_auto('data/documentos/catalogo_wp.csv')
GROUP BY page_slug, origen_tipo
ORDER BY enlaces DESC
LIMIT 20;
```

## Archivo

* [catalogo_wp.csv](../data/documentos/catalogo_wp.csv)
* Detalle de sesgos de rastreo en [limitaciones](../references/limitaciones.md).

[^portal-ine]: WordPress REST API v2 de `www.ine.gob.bo`.
[^contrato-dp]: Descriptor Frictionless `datasets/datapackage.yaml` y `wp_catalogo.schema.json`.
