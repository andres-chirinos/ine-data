---
type: Tabular Resource
title: familias_catalogo.csv — clasificación documental en familias INE
description: Una fila por cada uno de los 120 archivos descargados del portal INE, con su familia temática asignada, estado de procesamiento y metadatos de descarga.
tags:
- csv
- catalogo
- familias
- clasificacion
- ine
generated:
  by: process:ine_families.py/1.0
  at: '2026-11-18T20:26:00Z'
verified:
- by: process:ine_families.py/1.0
  at: '2026-11-18T20:26:00Z'
status: stable
stale_after: '2027-06-30T00:00:00Z'
sources:
- id: portal-ine
  resource: https://www.ine.gob.bo/
  title: Portal web del Instituto Nacional de Estadística (INE)
  author: Instituto Nacional de Estadística (INE)
  last_modified: '2026-11-18T00:00:00Z'
resource: ../data/familias_catalogo.csv
---

# familias_catalogo.csv

## Description & Domain Context

Catálogo clasificado de entrada para la normalización tabular por familias. Evalúa los **120 archivos** de `manifiesto.csv`: marca **115 como procesables** en **15 familias temáticas**, excluye **1 formulario/plantilla** (`FORMATO-INFORME-MENSUAL-EVENTUAL-2023.xlsx`) y excluye **4 diccionarios de base de datos** sin series temporales (`DICCIONARIO BD-*`). Se publica de forma idéntica en `data/familias_catalogo.csv` y `data/familias/catalogo.csv`.

* **Filas:** 120
* **Columnas:** 14
* **Tamaño:** 38.848 bytes
* **SHA-256:** `sha256:8f64dfa1b603c32cdbf5af3b4ca95eb75a6b47683f7c970a05757323e3a4f206`

## Data Dictionary & Semantic Anchors

| Columna | Tipo | Descripción |
| :--- | :--- | :--- |
| `familia` | string | Familia temática asignada (`empleo_remuneraciones`, `precios_ipc`, etc.); vacía para formularios. |
| `procesar` | string | `si` o `no`. |
| `es_formulario` | string | `si` para formularios o plantillas administrativas. |
| `motivo` | string | Motivo de exclusión cuando `procesar = no`. |
| `archivo` | string | Nombre del archivo descargado. |
| `relpath` | string | Ruta relativa registrada en el manifiesto (`crudos/<page_slug>/<archivo>`). |
| `extension` | string | Extensión en minúsculas (`.xlsx` o `.xls`). |
| `size_bytes` | integer | Tamaño del binario crudo en bytes. |
| `publicacion` | date | Fecha de publicación o período de referencia inferido (`AAAA-MM-DD`). |
| `requiere_conversion` | string | `si` para libros `.xls` convertidos con LibreOffice antes de la extracción. |
| `duplicado` | string | `si` para archivos `.ods` equivalentes a un `.xlsx` en el mismo directorio (`0` casos). |
| `sha256` | string | Digest SHA-256 del documento original. |
| `status_descarga` | string | Estado reportado por `manifiesto.csv` (`descargado`). |
| `page_slug` | string | Slug WordPress de la página de origen. |

## Operational Interaction & Example Queries

```sql
-- Distribución de archivos procesables y excluidos por familia
SELECT coalesce(nullif(familia, ''), '(formulario)') AS familia,
       procesar,
       count(*) AS archivos,
       sum(CAST(size_bytes AS BIGINT)) AS bytes
FROM read_csv_auto('data/familias_catalogo.csv')
GROUP BY 1, 2
ORDER BY archivos DESC;
```

## Archivo

* [familias_catalogo.csv](../data/familias_catalogo.csv)
* Precauciones sobre clasificación heurística en [limitaciones](../references/limitaciones.md).
