---
type: API Endpoint
title: API NADA de ANDA y bitácoras del INE Bolivia
description: Endpoints REST JSON y rutas HTML del catálogo ANDA (anda.ine.gob.bo) junto con los selectores de bitácoras libres wp-integrate del INE.
resource: https://anda.ine.gob.bo/index.php/api/catalog/search
tags:
- ine
- anda
- nada
- ddi
- api
- microdatos
- "TLP:CLEAR"
generated:
  by: process:ine_anda_scraper.py/1.0
  at: '2026-11-18T19:41:18Z'
verified:
- by: process:ine_anda_scraper.py/1.0
  at: '2026-11-18T19:41:18Z'
status: stable
stale_after: '2027-06-30T00:00:00Z'
sources:
- id: anda-ine
  resource: https://anda.ine.gob.bo/index.php
  title: Catálogo ANDA del INE Bolivia
  author: org:ine-bolivia
  last_modified: '2026-11-18T00:00:00Z'
- id: vitacora-ine
  resource: https://www.ine.gob.bo/wp-integrate/vitacora_es/
  title: Bitácora de descarga libre de microdatos INE
  author: org:ine-bolivia
  last_modified: '2026-11-18T00:00:00Z'
x-odkn:
  labels:
    pref_label:
      es: API NADA de ANDA y bitácoras INE
      en: INE Bolivia ANDA NADA API and microdata portals
  metadata:
  - standard: dcat/3.0
    ref: https://anda.ine.gob.bo/index.php
    publisher:
      name: Instituto Nacional de Estadística (INE)
      ref: https://www.ine.gob.bo/
    license: NOASSERTION
  relations:
  - predicate: skos:related
    path: /datasets/catalogo_anda_ine.md
  - predicate: skos:related
    path: /pipeline/ine_anda_scraper.md
---

# API NADA de ANDA y bitácoras del INE Bolivia

## Description & Domain Context

El Archivo Nacional de Datos del INE (`anda.ine.gob.bo`) opera sobre el software NADA y expone tanto un catálogo JSON como fichas HTML por estudio.[^anda-ine] Para las encuestas continuas y de hogares con liberación directa, el portal institucional mantiene además módulos embebidos `wp-integrate` con descarga sin autenticación.[^vitacora-ine]

* **Base ANDA:** `https://anda.ine.gob.bo/index.php`
* **Bitácora principal:** `https://www.ine.gob.bo/wp-integrate/vitacora_es/`
* **Extractor:** [ine_anda_scraper.py](../pipeline/ine_anda_scraper.md)

## Endpoints de ANDA

### 1. Búsqueda del catálogo

```http
GET https://anda.ine.gob.bo/index.php/api/catalog/search?ps=500
```

Devuelve JSON con `result.total` y `result.rows` (121 estudios registrados). Cada fila incluye `id`, `idno`, `title`, `repositoryid`, `year_start`, `year_end`, `form_model`, `link_da` y `authoring_entity`.

### 2. Exportación DDI JSON

```http
GET https://anda.ine.gob.bo/index.php/metadata/export/<study_id>/json
```

Entrega el registro DDI completo (`study_desc.study_info`, `study_desc.authoring_entity`, `doc_desc.producers` y `study_desc.data_access.dataset_use`).

### 3. Diccionario de variables y materiales relacionados

* **Diccionario:** `GET /index.php/catalog/<study_id>/data-dictionary` — tabla HTML `table.table-data-files tr.data-file-row` con el número de archivos y variables (42.246 variables en 656 archivos).
* **Materiales:** `GET /index.php/catalog/<study_id>/related-materials` — enlaces `/index.php/catalog/<study_id>/download/<material_id>` agrupados por `<fieldset>` (805 recursos).

### 4. Sondeo de acceso a microdatos

```http
GET https://anda.ine.gob.bo/index.php/catalog/<study_id>/get-microdata
```

Consultado con `allow_redirects=False` permite distinguir:

* **Redirección a `auth/login` (`301`/`302` o cabecera `Refresh`):** el estudio requiere cuenta en ANDA (`pedible_login_publico` o `pedible_licencia`).
* **Cuerpo con `"Data Access Not Available"`:** microdatos no habilitados en línea (`pedible_solicitud_ine`).
* **Enlace externo en contenido:** Redatam (`redatam.ine.gob.bo`, `datos.ine.gob.bo`) o repositorios externos (`dhsprogram.com`).

## Bitácoras `wp-integrate`

Las páginas de bases de datos del portal `www.ine.gob.bo` incrustan `iframe[src*="wp-integrate"]` (`vitacora_es/` con 53 entradas y `vitacora/` con 2 entradas). Cada página expone un `<select id="proyecto" name="proyecto">` cuyos `<option value="...">` identifican bases de encuestas descargables sin cuenta.

## Precauciones operativas

* **Certificados TLS:** algunas rutas de `anda.ine.gob.bo` y `www.ine.gob.bo` presentan cadenas de certificados intermedios incompletas; el cliente del pipeline emplea `verify=False` con reintentos exponenciales ante HTTP `>= 500`.
* **Cortesía de red:** respetar una pausa entre estudios (`--delay 0.15` s) para evitar saturar el servidor PHP/NADA.

[^anda-ine]: Catálogo NADA/ANDA del INE Bolivia (`anda.ine.gob.bo`).
[^vitacora-ine]: Bitácora de descarga libre de microdatos del portal INE (`wp-integrate/vitacora_es/`).
