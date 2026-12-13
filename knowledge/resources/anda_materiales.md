---
type: Tabular Resource
title: materiales_relacionados.csv — documentos asociados en ANDA
description: Inventario de 805 cuestionarios, documentos técnicos, reportes y archivos descargables asociados a los 121 estudios de ANDA del INE.
resource: /data/anda/materiales_relacionados.csv
tags:
- csv
- anda
- cuestionarios
- documentacion-tecnica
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
  resource: https://anda.ine.gob.bo/index.php/catalog
  title: Fichas de materiales relacionados en ANDA INE
  author: org:ine-bolivia
  last_modified: '2026-11-18T00:00:00Z'
- id: contrato-dp
  resource: /datasets/datapackage.yaml
  title: Data Package Frictionless v2.0 del bundle INE Bolivia
x-odkn:
  labels:
    pref_label:
      es: materiales_relacionados.csv — materiales ANDA INE
      en: materiales_relacionados.csv — INE ANDA related materials
  metadata:
  - path: /datasets/datapackage.yaml
    sha256: e8eaf38d249b0c383cfa4f21fd005778330a04092eaa1407378da4c337d0af65
    standard: datapackage/2.0
    format: yaml
  contracts:
  - path: /datasets/anda_materiales.schema.json
    sha256: 2f66ff28246e0fce90d394bc9a35e9f3657a913411b8bd43b1b7eccb6d214ed0
    standard: tableschema/2.0
    format: json
  distributions:
  - path: /data/anda/materiales_relacionados.csv
    sha256: 68817fe68f4e6375dcd2cce3dc1e5f018847296a9c71a40d49cab7bf13335fdb
    byte_size: 179169
    media_type: text/csv
    format: csv
  lineage:
  - relation: prov:wasDerivedFrom
    ref: https://anda.ine.gob.bo/index.php/catalog
  - relation: prov:wasGeneratedBy
    path: /pipeline/ine_anda_scraper.md
    engine: python
    job: ine_anda_scraper.py
    repository: https://github.com/andres-chirinos/ine-data
  relations:
  - predicate: skos:broader
    path: /datasets/catalogo_anda_ine.md
  - predicate: skos:related
    path: /resources/anda_estudios.md
---

# materiales_relacionados.csv

## Description & Domain Context

Reúne los **805 recursos complementarios** enlazados en las pestañas `/related-materials` de los 121 estudios de ANDA: documentación técnica (429), otros materiales (224), cuestionarios (92) y reportes (60).[^anda-ine] Predominan documentos PDF (665), archivos comprimidos ZIP/RAR (96) y hojas de cálculo XLSX/XLS (35). Todos cuentan con `download_url` directo sin necesidad de autenticación para acceder a metadatos y formularios censales/muestrales. El esquema tabular formal vive en [anda_materiales.schema.json](../datasets/anda_materiales.schema.json).[^contrato-dp]

* **Filas:** 805
* **Columnas:** 9
* **Tamaño:** 179.169 bytes
* **SHA-256:** `sha256:68817fe68f4e6375dcd2cce3dc1e5f018847296a9c71a40d49cab7bf13335fdb`

## Data Dictionary & Semantic Anchors

| Columna | Tipo | Descripción |
| :--- | :--- | :--- |
| `study_id` | string | Identificador del estudio padre en ANDA (`estudios.csv:id`). |
| `idno` | string | Código canónico DDI del estudio. |
| `study_title` | string | Título del estudio padre. |
| `material_id` | string | Identificador numérico único del material en ANDA. |
| `title` | string | Título descriptivo del documento o recurso. |
| `section` | string | Sección temática (`Documentación técnica`, `Otros materiales`, `Cuestionarios`, `Reportes`). |
| `format_hint` | string | Formato inferido (`PDF`, `ZIP`, `RAR`, `XLSX`, `XLS`, `DOCX`, `SPS`, `PNG`, `DOC`). |
| `size_hint` | string | Tamaño reportado en la interfaz de ANDA (p. ej. `739.34 KB`). |
| `download_url` | string | Enlace directo de descarga (`/catalog/<id>/download/<material_id>`). |

## Operational Interaction & Example Queries

```sql
-- Cuestionarios disponibles por estudio en PDF
SELECT idno, study_title, title, size_hint, download_url
FROM read_csv_auto('data/anda/materiales_relacionados.csv')
WHERE section = 'Cuestionarios' AND format_hint = 'PDF'
ORDER BY idno;
```

## Archivo

* [materiales_relacionados.csv](../data/anda/materiales_relacionados.csv)
* Contexto metodológico en [limitaciones](../references/limitaciones.md).

[^anda-ine]: Pestañas `/related-materials` del catálogo ANDA INE.
[^contrato-dp]: Descriptor Frictionless `datasets/datapackage.yaml` y `anda_materiales.schema.json`.
