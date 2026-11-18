---
type: Tabular Resource
title: catalogo_wp.csv — enlaces documentales del portal WordPress INE
description: Inventario completo de 2.378 enlaces a documentos Nextcloud y WP File Download descubiertos al rastrear 463 páginas y 200 entradas del portal web del INE.
tags:
- csv
- wordpress
- nextcloud
- inventario
- ine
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
  author: Instituto Nacional de Estadística (INE)
  last_modified: '2026-11-18T00:00:00Z'
resource: ../data/documentos/catalogo_wp.csv
---

# catalogo_wp.csv

## Description & Domain Context

Resultado completo del rastreo de contenido publicado en `www.ine.gob.bo` mediante la WordPress REST API v2. Registra **2.378 enlaces** (**2.273 URLs únicas**) distribuidos en **229 `page_slug` temáticos**: 1.734 enlaces hacia compartidos de Nextcloud (`nube.ine.gob.bo`) y 644 enlaces de WP File Download (`/index.php/descarga/...`). Sirve como universo candidato del cual se seleccionaron en round-robin los 120 archivos tabulares del manifiesto.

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
