---
type: Tabular Resource
title: estudios.csv — catálogo de estudios ANDA del INE
description: Inventario de los 121 estudios de ANDA del INE Bolivia con clasificación de acceso a microdatos, conteo de variables, materiales y enlace con bitácoras libres.
resource: /data/anda/estudios.csv
tags:
- csv
- anda
- microdatos
- ddi
- ine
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
  resource: https://anda.ine.gob.bo/index.php/api/catalog/search
  title: API de búsqueda del catálogo ANDA INE
  author: org:ine-bolivia
  last_modified: '2026-11-18T00:00:00Z'
- id: contrato-dp
  resource: /datasets/datapackage.yaml
  title: Data Package Frictionless v2.0 del bundle INE Bolivia
x-odkn:
  labels:
    pref_label:
      es: estudios.csv — catálogo ANDA INE
      en: estudios.csv — INE ANDA studies catalog
  metadata:
  - path: /datasets/datapackage.yaml
    sha256: e8eaf38d249b0c383cfa4f21fd005778330a04092eaa1407378da4c337d0af65
    standard: datapackage/2.0
    format: yaml
  contracts:
  - path: /datasets/anda_estudios.schema.json
    sha256: 5ef13df2c10102dbe5b1e802785323caa7b9ebd57f23bd5106c3d5ff1a8c8da7
    standard: tableschema/2.0
    format: json
  distributions:
  - path: /data/anda/estudios.csv
    sha256: 67a61ec0cba5371af7c67f7a4bfbbe43ab55706d3b4cbdb1bb5b64cb9c9af2cb
    byte_size: 482557
    media_type: text/csv
    format: csv
  lineage:
  - relation: prov:wasDerivedFrom
    ref: https://anda.ine.gob.bo/index.php/api/catalog/search
  - relation: prov:wasGeneratedBy
    path: /pipeline/ine_anda_scraper.md
    engine: python
    job: ine_anda_scraper.py
    repository: https://github.com/andres-chirinos/ine-data
  relations:
  - predicate: skos:broader
    path: /datasets/catalogo_anda_ine.md
  - predicate: skos:related
    path: /variables/estado_acceso.md
---

# estudios.csv

## Description & Domain Context

Tabla maestra de los **121 estudios** publicados en el Archivo Nacional de Datos (ANDA) del INE Bolivia (`censos`, `encuestas`, `registros estadísticos`, `estadísticas agregadas` e `indicadores`).[^anda-ine] Cruza los metadatos DDI JSON y el sondeo de `/get-microdata` con las bitácoras públicas de descarga del portal web del INE. El contrato físico de sus 21 columnas vive en [anda_estudios.schema.json](../datasets/anda_estudios.schema.json).[^contrato-dp]

* **Filas:** 121
* **Columnas:** 21
* **Tamaño:** 482.557 bytes
* **SHA-256:** `sha256:67a61ec0cba5371af7c67f7a4bfbbe43ab55706d3b4cbdb1bb5b64cb9c9af2cb`

## Data Dictionary & Semantic Anchors

| Columna | Tipo | Descripción |
| :--- | :--- | :--- |
| `id` | string | Identificador numérico interno del estudio en ANDA. |
| `idno` | string | Código canónico DDI (p. ej. `BOL-INE-EH-2025`). |
| `title` | string | Título oficial del estudio. |
| `repositoryid` | string | Colección ANDA (`ENCUESTAS`, `REGISTROS_ESTADISTICOS`, `CENSOS`, `INDICADORES`, `ESTADISTICAS_AGREGADAS`, `central`). |
| `year_start` | integer | Año de inicio del operativo (`0` si no especificado en ANDA). |
| `year_end` | integer | Año de cierre del operativo (`0` si no especificado en ANDA). |
| `form_model` | string | Modelo de acceso declarado en ANDA (`data_na`, `public`, `remote`, `licensed`). |
| `estado_acceso` | string | Clasificación normalizada ([Variable `estado_acceso`](../variables/estado_acceso.md)). |
| `accion_acceso` | string | Instrucción accionable con la URL exacta de descarga o solicitud. |
| `link_da` | string | Enlace externo directo reportado en ANDA o detectado en `get-microdata`. |
| `vitacora_match` | string | Coincidencias emparejadas en `bitacora_microdatos_ine.csv`. |
| `n_archivos_datos` | integer | Número de archivos de datos documentados en `/data-dictionary`. |
| `n_variables` | integer | Total de variables documentadas en el diccionario DDI. |
| `n_materiales` | integer | Cantidad de materiales relacionados descargables. |
| `url_ficha` | string | URL de la ficha pública en ANDA. |
| `url_ddi_json` | string | Endpoint de exportación DDI en formato JSON. |
| `url_get_microdata` | string | Ruta de solicitud o acceso a microdatos en ANDA. |
| `cobertura` | string | Cobertura geográfica declarada en el DDI. |
| `unidad_analisis` | string | Unidad de observación o análisis. |
| `productor` | string | Entidad productora y rol DDI. |
| `resumen` | string | Abstract o notas metodológicas extraídas del DDI. |

## Operational Interaction & Example Queries

```sql
-- Conteo de estudios por estado de acceso y variables documentadas
SELECT estado_acceso, count(*) AS estudios, sum(CAST(n_variables AS INTEGER)) AS variables
FROM read_csv_auto('data/anda/estudios.csv')
GROUP BY estado_acceso
ORDER BY estudios DESC;
```

## Archivo y notas

* Archivo físico: [estudios.csv](../data/anda/estudios.csv)
* Revisa las [limitaciones de emparejamiento y cobertura](../references/limitaciones.md) antes de automatizar solicitudes.

[^anda-ine]: API de búsqueda del catálogo ANDA INE (`anda.ine.gob.bo`).
[^contrato-dp]: Descriptor Frictionless `datasets/datapackage.yaml` y `anda_estudios.schema.json`.
