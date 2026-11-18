---
okf_version: '0.2'
type: dcat:Dataset
id: ine_bolivia_estadisticas
title: Estadísticas Oficiales y Catálogo ANDA del INE Bolivia
description: Catálogo completo de microdatos ANDA (121 estudios DDI), inventario del portal WordPress/Nextcloud (2.378 enlaces) y 15 familias tabulares normalizadas (700.965 filas y 17.567 series) del Instituto Nacional de Estadística (INE) de Bolivia.
conformsTo: https://openknowledge.org/okf/v0.2
publisher:
  name: Instituto Nacional de Estadística (INE)
  url: https://www.ine.gob.bo/
spatial:
  country: BO
temporal:
  start: '1976-01-01T00:00:00Z'
  end: '2026-12-31T00:00:00Z'
  frequency: irregular
license: NOASSERTION
tags:
- ine
- bolivia
- estadisticas
- anda
- microdatos
- familias-tabulares
- series-temporales
resources:
- name: anda_estudios
  path: data/anda/estudios.csv
  format: csv
  rows: 121
  columns: 21
  bytes: 482557
  hash: sha256:67a61ec0cba5371af7c67f7a4bfbbe43ab55706d3b4cbdb1bb5b64cb9c9af2cb
- name: anda_materiales_relacionados
  path: data/anda/materiales_relacionados.csv
  format: csv
  rows: 805
  columns: 9
  bytes: 179169
  hash: sha256:68817fe68f4e6375dcd2cce3dc1e5f018847296a9c71a40d49cab7bf13335fdb
- name: anda_bitacora_microdatos
  path: data/anda/bitacora_microdatos_ine.csv
  format: csv
  rows: 55
  columns: 6
  bytes: 6650
  hash: sha256:b7b58350b69133939652f92990f4dc7a9558d018b2f7cc59fc84848d328213db
- name: wp_catalogo_documentos
  path: data/documentos/catalogo_wp.csv
  format: csv
  rows: 2378
  columns: 10
  bytes: 843349
  hash: sha256:de17da2e9aced540be6b73989f870669f05ef39abca6f67d26c8d40a0d7f73ad
- name: familias_catalogo
  path: data/familias_catalogo.csv
  format: csv
  rows: 120
  columns: 14
  bytes: 38848
  hash: sha256:8f64dfa1b603c32cdbf5af3b4ca95eb75a6b47683f7c970a05757323e3a4f206
- name: familias_resumen
  path: data/familias_resumen.json
  format: json
  bytes: 766
  hash: sha256:6f77a8ae208b1cc8d96aa28e59ec0cbb565b605443b3d35de7443db666206349
sources:
- id: anda-ine
  resource: https://anda.ine.gob.bo/index.php
  title: Catálogo ANDA del INE Bolivia
  author: Instituto Nacional de Estadística (INE)
  last_modified: '2026-11-18T00:00:00Z'
- id: portal-ine
  resource: https://www.ine.gob.bo/
  title: Portal WordPress y Nextcloud del INE Bolivia
  author: Instituto Nacional de Estadística (INE)
  last_modified: '2026-11-18T00:00:00Z'
- id: vitacora-ine
  resource: https://www.ine.gob.bo/wp-integrate/vitacora_es/
  title: Bitácoras de descarga libre de microdatos INE
  author: Instituto Nacional de Estadística (INE)
  last_modified: '2026-11-18T00:00:00Z'
generated:
  by: process:ine_lineage.py/1.0
  at: '2026-11-18T22:00:00Z'
verified:
- by: process:ine_anda_scraper.py/1.0
  at: '2026-11-18T19:41:18Z'
- by: process:ine_wp_scraper.py/1.0
  at: '2026-11-18T19:44:21Z'
- by: process:ine_tidy_families.py/1.0
  at: '2026-11-18T21:19:00Z'
- by: process:ine_archive.py/1.0
  at: '2026-11-18T22:00:00Z'
status: stable
stale_after: '2027-06-30T00:00:00Z'
---

# Estadísticas Oficiales y Catálogo ANDA del INE Bolivia

Este bundle documenta el ecosistema de datos estadísticos del Instituto Nacional de Estadística (INE) de Bolivia en dos vertientes complementarias: el catálogo completo de **121 estudios de microdatos en ANDA** (clasificados por accesibilidad libre o pedible) y **15 familias de cuadros tabulares** extraídas del portal `www.ine.gob.bo` y normalizadas a CSV/Parquet con linaje verificable hacia Internet Archive.

## Contenido

* [Dataset: Catálogo ANDA del INE](datasets/catalogo_anda_ine.md) - Inventario de 121 estudios, acceso libre vs. pedible y guía de descarga.
* [Dataset: Familias de documentos tabulares](datasets/familias_documentos_ine.md) - Cobertura de 15 familias (700.965 filas, 17.567 series).
* [Recursos tabulares](resources/index.md) - Diccionarios de `estudios.csv`, `materiales_relacionados.csv`, `catalogo_wp.csv` y `familias_catalogo.csv`.
* [APIs del INE y ANDA](api/index.md) - Contratos de `anda.ine.gob.bo`, `wp-json/wp/v2` y Nextcloud.
* [Etapa 01: ine_anda_scraper.py](pipeline/ine_anda_scraper.md) - Extracción de catálogo ANDA, DDI JSON y bitácoras libres.
* [Etapa 02: ine_wp_scraper.py](pipeline/ine_wp_scraper.md) - Rastreo WordPress y descarga round-robin de 120 hojas tabulares.
* [Etapa 03: ine_families.py](pipeline/ine_families.md) - Clasificación temática en 15 familias y exclusión de formularios/diccionarios.
* [Etapa 04: ine_tidy_families.py](pipeline/ine_tidy_families.md) - Normalización `unpivotr` a paneles tidy CSV/Parquet.
* [Etapa 05: ine_archive.py](pipeline/ine_archive.md) - Respaldo permanente en Internet Archive y limpieza de crudos locales.
* [Etapa 06: ine_lineage.py](pipeline/ine_lineage.md) - Registro de linaje en `datapackage.json` y validación con `datamesh-sdk`.
* [Referencias](references/index.md) - Glosario, fuentes de procedencia y limitaciones.
* [Historial de cambios](log.md) - Bitácora cronológica del bundle.

## Cifras clave

| Indicador | Valor |
| :--- | ---: |
| Estudios catalogados en ANDA | 121 |
| Estudios libres (`libre_directo` + `libre_redatam`) | 34 |
| Estudios pedibles (`login` + `solicitud` + `licencia`) | 87 |
| Variables documentadas en DDI ANDA | 42.246 |
| Materiales relacionados ANDA | 805 |
| Enlaces descubiertos en WordPress INE | 2.378 |
| Documentos crudos archivados en IA (`archivo.csv`) | 120 |
| Familias tabulares normalizadas | 15 |
| Filas totales en paneles tidy | 700.965 |
| Series temporales únicas | 17.567 |

## Inicio rápido

```python
import pandas as pd

estudios = pd.read_csv("data/anda/estudios.csv")
print(estudios["estado_acceso"].value_counts())

ipc = pd.read_parquet("data/familias/precios_ipc/datos.parquet")
print(ipc.head())
```

```sql
-- DuckDB: cobertura por familia desde el catálogo consolidado de series
SELECT familia, count(*) AS series, sum(n_observaciones) AS observaciones
FROM read_csv_auto('data/familias/catalogo_series.csv')
GROUP BY familia
ORDER BY observaciones DESC;
```

## Procedencia y licencia

Los datos pertenecen al Instituto Nacional de Estadística (INE) de Bolivia; el bundle declara `NOASSERTION` y conserva únicamente metadatos, series agregadas y punteros verificables hacia Internet Archive. Consulte [Fuentes](references/fuentes.md) para más detalle.
