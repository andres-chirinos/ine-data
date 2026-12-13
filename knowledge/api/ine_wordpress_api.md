---
type: API Endpoint
title: WordPress REST API y compartidos Nextcloud del INE
description: Contrato observado en wp-json/wp/v2 de www.ine.gob.bo, patrones de enlaces documentales (Nextcloud, WP File Download) y resolución de nombres vía cabeceras HTTP.
resource: https://www.ine.gob.bo/wp-json/wp/v2
tags:
- ine
- wordpress
- nextcloud
- rest-api
- scraping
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
- id: wp-api-ine
  resource: https://www.ine.gob.bo/wp-json/wp/v2
  title: WordPress REST API v2 del INE Bolivia
  author: org:ine-bolivia
  last_modified: '2026-11-18T00:00:00Z'
x-odkn:
  labels:
    pref_label:
      es: WordPress REST API y Nextcloud INE
      en: INE Bolivia WordPress REST API and Nextcloud shares
  metadata:
  - standard: dcat/3.0
    ref: https://www.ine.gob.bo/wp-json/wp/v2
    publisher:
      name: Instituto Nacional de Estadística (INE)
      ref: https://www.ine.gob.bo/
    license: NOASSERTION
  relations:
  - predicate: skos:related
    path: /datasets/familias_documentos_ine.md
  - predicate: skos:related
    path: /resources/wp_catalogo.md
  - predicate: skos:related
    path: /pipeline/ine_wp_scraper.md
---

# WordPress REST API y compartidos Nextcloud del INE

## Description & Domain Context

El portal principal del INE (`www.ine.gob.bo`) publica sus cuadros estadísticos en páginas y entradas WordPress cuyos cuerpos HTML apuntan mayoritariamente a enlaces compartidos en Nextcloud (`nube.ine.gob.bo`) y al gestor WP File Download.[^wp-api-ine]

* **Endpoint base:** `https://www.ine.gob.bo/wp-json/wp/v2`
* **Colecciones:** `pages` (463 escaneadas) y `posts` (200 recientes escaneados)
* **Extractor:** [ine_wp_scraper.py](../pipeline/ine_wp_scraper.md)

## Descubrimiento paginado

```http
GET https://www.ine.gob.bo/wp-json/wp/v2/pages?per_page=100&page=1&_fields=id,slug,title,link,parent,modified_gmt,content
```

El endpoint entrega las cabeceras `X-WP-Total` y `X-WP-TotalPages`. Ante errores PHP `500` provocados por páginas individuales malformadas en el CMS, el scraper reduce adaptativamente `per_page` hasta `1` para aislar únicamente los registros defectuosos (en este rastreo solo falló `pages` en `offset=464`).

## Patrones de enlaces documentales

1. **Nextcloud (`nextcloud`, 1.734 enlaces):**
   `https://nube.ine.gob.bo/(index.php/)?s/<token>(/download)?` se normaliza a `https://nube.ine.gob.bo/index.php/s/<token>/download`.
2. **WP File Download (`wp_file_download`, 644 enlaces):**
   `https://(www.)ine.gob.bo/(index.php/)?descarga/<cat_id>/<cat_slug>/<file_id>/<filename>`.
3. **Uploads directos (`wp_upload`, 0 en el corte actual):**
   rutas bajo `/wp-content/uploads/` terminadas en `.xlsx`, `.xls`, `.ods`, `.csv` o `.zip`.

## Resolución de formato y nombre en Nextcloud

Los enlaces compartidos de Nextcloud no exponen extensión en la URL y con frecuencia responden PDF o documentos Word en lugar de hojas de cálculo. Antes de confirmar una descarga tabular, el cliente:

1. Envía `HEAD` (y recurre a `GET` con `stream=True` si `HEAD` devuelve `405`/`501` o omite metadatos).
2. Descarta respuestas con `Content-Type` no tabular (`application/pdf`, `text/html`, `application/zip`, `image/*`, etc.).
3. Decodifica `Content-Disposition` (`filename*` RFC 5987 o `filename`) o mapea `Content-Type` (`spreadsheetml`, `ms-excel`, `oasis.opendocument.spreadsheet`, `text/csv`) para verificar que la extensión sea `.xlsx`, `.xls`, `.ods` o `.csv`.

[^wp-api-ine]: WordPress REST API v2 de `www.ine.gob.bo`.
