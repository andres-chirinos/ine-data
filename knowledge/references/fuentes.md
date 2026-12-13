---
type: Reference
title: Fuentes, procedencia y licencia
description: Origen primario de los datos del INE Bolivia, cadena de trazabilidad, respaldo permanente en Internet Archive y términos de reutilización.
tags:
- fuentes
- procedencia
- licencia
- internet-archive
- "TLP:CLEAR"
generated:
  by: process:ine_lineage.py/1.0
  at: '2026-11-18T21:30:00Z'
verified:
- by: process:ine_archive.py/1.0
  at: '2026-11-18T21:30:00Z'
status: stable
stale_after: '2027-06-30T00:00:00Z'
sources:
- id: anda-ine
  resource: https://anda.ine.gob.bo/index.php
  title: Catálogo ANDA del INE Bolivia
  author: org:ine-bolivia
  last_modified: '2026-11-18T00:00:00Z'
- id: portal-ine
  resource: https://www.ine.gob.bo/
  title: Portal web del INE Bolivia
  author: org:ine-bolivia
  last_modified: '2026-11-18T00:00:00Z'
- id: ia-respaldo
  resource: https://archive.org/details/ine-documentos-respaldo-20261118
  title: Internet Archive — respaldo de documentos crudos INE Bolivia
  author: team:ine-data
  last_modified: '2026-11-18T00:00:00Z'
x-odkn:
  labels:
    pref_label:
      es: Fuentes, procedencia y licencia INE Bolivia
      en: INE Bolivia data sources, provenance, and licensing
  relations:
  - predicate: skos:related
    path: /datasets/catalogo_anda_ine.md
  - predicate: skos:related
    path: /datasets/familias_documentos_ine.md
---

# Fuentes, procedencia y licencia

## Fuentes primarias

* **Catálogo de microdatos y DDI:** [ANDA INE](https://anda.ine.gob.bo/index.php) (`api/catalog/search`, `/metadata/export/<id>/json`, `/catalog/<id>/data-dictionary`, `/catalog/<id>/related-materials` y `/catalog/<id>/get-microdata`).[^anda-ine]
* **Portal institucional y cuadros estadísticos:** [INE Bolivia](https://www.ine.gob.bo/) vía WordPress REST API (`wp-json/wp/v2/pages` y `posts`), enlaces a Nextcloud (`nube.ine.gob.bo`) y módulo WP File Download (`/index.php/descarga/...`).[^portal-ine]
* **Bitácoras de descarga libre:** [`wp-integrate/vitacora_es/`](https://www.ine.gob.bo/wp-integrate/vitacora_es/) y [`wp-integrate/vitacora/`](https://www.ine.gob.bo/wp-integrate/vitacora/).
* **Respaldo permanente de crudos:** ítem público [`ine-documentos-respaldo-20261118`](https://archive.org/details/ine-documentos-respaldo-20261118) en Internet Archive.[^ia-respaldo]

## Cadena de procedencia

1. **Etapa 01 (ANDA):** descubre 121 estudios, 656 archivos de datos documentados, 42.246 variables, 805 materiales relacionados y 55 bases en bitácoras web.
2. **Etapa 02 (WordPress):** escanea 463 páginas y 200 entradas, cataloga 2.378 enlaces (2.273 URLs únicas) y descarga 120 hojas tabulares (`.xlsx` y `.xls`, 42.438.809 bytes) en round-robin por `page_slug`.
3. **Etapa 03 (Familias):** clasifica los 120 documentos en 15 familias temáticas (115 procesables, 1 formulario y 4 diccionarios excluidos).
4. **Etapa 04 (Tidy):** convierte hojas `.xls` vía LibreOffice en caché temporal y normaliza 115 libros a 15 paneles tidy (700.965 filas y 17.567 series).
5. **Etapa 05 (Archivo):** respalda los 120 crudos en `archive.org/download/ine-documentos-respaldo-20261118/<sha256><ext>`, verifica SHA-256 y elimina los binarios crudos locales.
6. **Etapa 06 (Linaje):** registra todos los hashes, punteros permanentes y transformaciones en `datapackage.json` y valida el grafo con `datamesh-sdk`.

## Licencia

El bundle declara `NOASSERTION`. Las cifras estadísticas, cuestionarios y microdatos pertenecen al Instituto Nacional de Estadística (INE) del Estado Plurinacional de Bolivia y su reutilización debe respetar las condiciones de difusión oficial del organismo. Este repositorio no redistribuye microdatos personales ni binarios crudos locales; solo conserva catálogos de metadatos, paneles tabulares agregados y punteros verificables hacia Internet Archive.

## Cita sugerida

> Instituto Nacional de Estadística (INE) de Bolivia. *Catálogo ANDA y cuadros estadísticos publicados en ine.gob.bo*, consultado el 18/11/2026. Extraído, normalizado y trazado en el bundle `ine_bolivia_estadisticas`.

[^anda-ine]: Catálogo ANDA del INE Bolivia (`anda.ine.gob.bo`).
[^portal-ine]: Portal web institucional del INE Bolivia (`www.ine.gob.bo`).
[^ia-respaldo]: Ítem público `ine-documentos-respaldo-20261118` en Internet Archive.
