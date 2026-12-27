---
type: Dataset
title: Familias de documentos tabulares del INE Bolivia
description: Catálogo y paneles normalizados de 15 familias temáticas construidas desde 115 hojas de cálculo del portal ine.gob.bo (700.965 filas y 17.567 series).
resource: https://raw.githubusercontent.com/andres-chirinos/ine-data/main/data/familias/catalogo_series.csv
tags:
- ine
- bolivia
- familias
- series-temporales
- parquet
- csv
- "TLP:CLEAR"
generated:
  by: process:ine_tidy_families.py/1.0
  at: '2026-11-18T21:19:00Z'
verified:
- by: process:ine_tidy_families.py/1.0
  at: '2026-11-18T21:19:00Z'
status: stable
stale_after: '2027-06-30T00:00:00Z'
sources:
- id: portal-ine
  resource: https://www.ine.gob.bo/
  title: Portal web del Instituto Nacional de Estadística (INE)
  author: org:ine-bolivia
  last_modified: '2026-11-18T00:00:00Z'
- id: contrato-dp
  resource: /datasets/datapackage.yaml
  title: Data Package Frictionless v2.0 del bundle INE Bolivia
x-odkn:
  labels:
    pref_label:
      es: Familias de documentos tabulares del INE Bolivia
      en: INE Bolivia Normalized Tabular Statistical Families
    alt_label:
      es:
      - Paneles tidy INE Bolivia
      - Series temporales tabulares INE
      en:
      - INE Bolivia Time-Series Panels
  coverage:
    temporal:
      start: '1980-01-01'
      end: '2026-12-01'
    spatial_bbox:
    - -69.64
    - -22.9
    - -57.45
    - -9.67
  metadata:
  - path: /datasets/datapackage.yaml
    sha256: 5564328eb6fdc95d379741045eb88cdf7e426e7bf8e005b110b0d242d88d690b
    standard: datapackage/2.0
    format: yaml
    license: NOASSERTION
    publisher:
      name: Instituto Nacional de Estadística (INE)
      ref: https://www.ine.gob.bo/
  - path: /datapackage.json
    sha256: 6f6fe8aff8d6bc4e4367595142696b015a7a51da4919a59a6045611ade5d3649
    standard: datapackage/2.0
    format: json
    license: NOASSERTION
  contracts:
  - path: /datasets/familia_datos.schema.json
    sha256: 59dbd3f89a6665e8f0e35b42d5b83badfe77913e3e86dc54740ac1497ebadebd
    standard: tableschema/2.0
    format: json
    title: Table Schema v2.0 de paneles tidy por familia (13 columnas)
  - path: /datasets/catalogo_series.schema.json
    sha256: aa329304e6fbe9c3d2dd758519874c338349cd2b9159e02ab5cd4f605144c9ad
    standard: tableschema/2.0
    format: json
    title: Table Schema v2.0 de catalogo_series.csv (9 columnas)
  - path: /datasets/familias_catalogo.schema.json
    sha256: 63e166c876483cc5b78a2eb767f72142861b4b8f3e7b469c532f7497d5b33d7e
    standard: tableschema/2.0
    format: json
    title: Table Schema v2.0 de familias_catalogo.csv (14 columnas)
  distributions:
  - ref: https://raw.githubusercontent.com/andres-chirinos/ine-data/main/data/familias/catalogo_series.csv
    sha256: 3c2c91ac5568c209d3e8273ccd1eeeb60e024a443162c93a7a72310631ebc264
    byte_size: 6464006
    media_type: text/csv
    format: csv
    title: Catálogo consolidado de 17.567 series temporales
  - ref: https://raw.githubusercontent.com/andres-chirinos/ine-data/main/data/familias_catalogo.csv
    sha256: 91170f183cb1e7976db0496935574a276b5daf54a886e191dcf8a85b10a0201a
    byte_size: 38727
    media_type: text/csv
    format: csv
    title: Catálogo de clasificación de 120 archivos crudos
  - ref: https://raw.githubusercontent.com/andres-chirinos/ine-data/main/data/familias/agropecuaria_produccion/datos.csv
    sha256: f1d28ec020bbc48ea91425c155c313302177badc1058828807fa0a2d7f06839d
    byte_size: 14867581
    media_type: text/csv
    format: csv
    title: Familia agropecuaria_produccion (CSV)
  - ref: https://raw.githubusercontent.com/andres-chirinos/ine-data/main/data/familias/atencion_usuario/datos.csv
    sha256: 4a155d5c571d402df785c809d196cec81501f7aeecf2d448226c14543f0a1665
    byte_size: 1109637
    media_type: text/csv
    format: csv
    title: Familia atencion_usuario (CSV)
  - ref: https://raw.githubusercontent.com/andres-chirinos/ine-data/main/data/familias/comercio_exterior/datos.parquet
    sha256: 816a42582b51f38a94bc6faf86f870e9165f9869ac9405f157e772437ca79132
    byte_size: 1650377
    media_type: application/vnd.apache.parquet
    format: parquet
    title: Familia comercio_exterior (Parquet)
  - ref: https://raw.githubusercontent.com/andres-chirinos/ine-data/main/data/familias/construccion_vivienda/datos.csv
    sha256: d8298b3dd52f04f4dc391301372406ce8029740d5d21dc195ffa26e01345211d
    byte_size: 13588627
    media_type: text/csv
    format: csv
    title: Familia construccion_vivienda (CSV)
  - ref: https://raw.githubusercontent.com/andres-chirinos/ine-data/main/data/familias/cuentas_nacionales_pib/datos.csv
    sha256: 424fa64902e1ed6a2e7b793bf602c99ba336a4582859d15439c318fe6b52a5bf
    byte_size: 1266017
    media_type: text/csv
    format: csv
    title: Familia cuentas_nacionales_pib (CSV)
  - ref: https://raw.githubusercontent.com/andres-chirinos/ine-data/main/data/familias/demografia_salud_educacion/datos.csv
    sha256: 160a55887420ef7bf7bb890f509431297f656c48e090736e05e02dd296c1b210
    byte_size: 3092086
    media_type: text/csv
    format: csv
    title: Familia demografia_salud_educacion (CSV)
  - ref: https://raw.githubusercontent.com/andres-chirinos/ine-data/main/data/familias/empleo_remuneraciones/datos.csv
    sha256: a32301eed04e7e86ec2b6fc5e6ebd5b9e7af5ce1f7d6ce3af7708efeeac41c9c
    byte_size: 38423457
    media_type: text/csv
    format: csv
    title: Familia empleo_remuneraciones (CSV)
  - ref: https://raw.githubusercontent.com/andres-chirinos/ine-data/main/data/familias/encuestas_sociales/datos.csv
    sha256: f2d71055d3933fb1ae9bfed30235687c2e37ed617d2f00c282a6076baaa44fcd
    byte_size: 2170740
    media_type: text/csv
    format: csv
    title: Familia encuestas_sociales (CSV)
  - ref: https://raw.githubusercontent.com/andres-chirinos/ine-data/main/data/familias/hidrocarburos_mineria/datos.csv
    sha256: e74e1a9216692d9dc7834b70afb7235c5fb3dfd651f62a6c0c5fd365b30163cb
    byte_size: 5205475
    media_type: text/csv
    format: csv
    title: Familia hidrocarburos_mineria (CSV)
  - ref: https://raw.githubusercontent.com/andres-chirinos/ine-data/main/data/familias/industria_manufacturera/datos.csv
    sha256: 834692f5f4cb130a4545ead070884491ee757fb43e6567e519c3fb59f8f85180
    byte_size: 558547
    media_type: text/csv
    format: csv
    title: Familia industria_manufacturera (CSV)
  - ref: https://raw.githubusercontent.com/andres-chirinos/ine-data/main/data/familias/matrices_insumo_producto/datos.csv
    sha256: ffb07c3b0c07fe68633ac0c3c3f06d1e8d5668f772ab0cad97519ca48d6ec2c8
    byte_size: 1094179
    media_type: text/csv
    format: csv
    title: Familia matrices_insumo_producto (CSV)
  - ref: https://raw.githubusercontent.com/andres-chirinos/ine-data/main/data/familias/medio_ambiente_clima/datos.csv
    sha256: e38778e9451f3cf1ae2ef197d51789db2854fd1a29ec78ea7f7fbc4fdfdbee1b
    byte_size: 6090732
    media_type: text/csv
    format: csv
    title: Familia medio_ambiente_clima (CSV)
  - ref: https://raw.githubusercontent.com/andres-chirinos/ine-data/main/data/familias/precios_ipc/datos.parquet
    sha256: fed45315470df46ff8b00f747297ae89f469d133ac4edfea1f74c2219b597dec
    byte_size: 1070351
    media_type: application/vnd.apache.parquet
    format: parquet
    title: Familia precios_ipc (Parquet)
  - ref: https://raw.githubusercontent.com/andres-chirinos/ine-data/main/data/familias/transporte_comunicaciones/datos.csv
    sha256: 1152c89e6f7b7f36467533766901993b012a86136e20d70773d404efff7046b4
    byte_size: 2852734
    media_type: text/csv
    format: csv
    title: Familia transporte_comunicaciones (CSV)
  - ref: https://raw.githubusercontent.com/andres-chirinos/ine-data/main/data/familias/turismo_servicios/datos.csv
    sha256: 799593bae4cdde7c11c2db53e72d2c7d2f257f1cdbb1568b3aa00498a9fb3f3f
    byte_size: 4398227
    media_type: text/csv
    format: csv
    title: Familia turismo_servicios (CSV)
  lineage:
  - relation: prov:wasDerivedFrom
    ref: https://www.ine.gob.bo/
    title: Portal WordPress y Nextcloud del INE Bolivia
  - relation: prov:wasDerivedFrom
    ref: https://archive.org/details/ine-documentos-respaldo-20261118
    title: Respaldo permanente en Internet Archive de 120 crudos INE
  - relation: prov:wasGeneratedBy
    path: /pipeline/ine_families.md
    engine: python
    job: ine_families.py
    repository: https://github.com/andres-chirinos/ine-data
  - relation: prov:wasGeneratedBy
    path: /pipeline/ine_tidy_families.md
    engine: python
    job: ine_tidy_families.py
    repository: https://github.com/andres-chirinos/ine-data
  relations:
  - predicate: dct:spatial
    ref: wd:Q750
  - predicate: skos:related
    path: /resources/familias_catalogo.md
  - predicate: skos:related
    path: /resources/wp_catalogo.md
  - predicate: skos:related
    path: /api/ine_wordpress_api.md
  - predicate: skos:related
    path: /classifications/familias_tematicas.md
  - predicate: skos:related
    path: /crosswalks/ine_departamentos_a_ine_dpa.md
  - predicate: skos:related
    path: /rules/unidades_heterogeneas.md
  - predicate: skos:related
    path: /computations/cobertura_familias_series.md
---

# Familias de documentos tabulares del INE Bolivia

## Description & Domain Context

El portal WordPress del INE distribuye cuadros estadísticos oficiales en Excel (`.xlsx` y `.xls`) mediante enlaces Nextcloud y WP File Download.[^portal-ine] De **120 archivos descargados** en `manifiesto.csv`, [ine_families.py](../pipeline/ine_families.md) clasificó **115 como procesables** en **15 familias temáticas** (excluyendo 1 plantilla administrativa y 4 diccionarios sin series). Posteriormente, [ine_tidy_families.py](../pipeline/ine_tidy_families.md) extrajo **700.965 filas** y **17.567 series** con **0 errores**.

Las familias cuyo archivo CSV supera 45 MiB (`comercio_exterior` y `precios_ipc`) se exportaron en formato **Apache Parquet** (`zstd`) para mantener cada artefacto bajo el límite de GitHub.

## Cobertura de las 15 familias

| Familia | Archivos | Hojas OK | Filas | Series | Formato | Tamaño (bytes) |
| :--- | ---: | ---: | ---: | ---: | :--- | ---: |
| `agropecuaria_produccion` | 3 | 21 | 34.684 | 829 | `csv` | 14.867.581 |
| `atencion_usuario` | 2 | 22 | 2.304 | 2.304 | `csv` | 1.109.637 |
| `comercio_exterior` | 7 | 23 | 182.459 | 1.085 | `parquet` | 1.650.377 |
| `construccion_vivienda` | 7 | 20 | 23.897 | 339 | `csv` | 13.588.627 |
| `cuentas_nacionales_pib` | 6 | 6 | 2.578 | 405 | `csv` | 1.266.017 |
| `demografia_salud_educacion` | 9 | 9 | 6.961 | 526 | `csv` | 3.092.086 |
| `empleo_remuneraciones` | 37 | 46 | 68.077 | 1.011 | `csv` | 38.423.457 |
| `encuestas_sociales` | 9 | 10 | 4.050 | 1.069 | `csv` | 2.170.740 |
| `hidrocarburos_mineria` | 5 | 11 | 10.255 | 116 | `csv` | 5.205.475 |
| `industria_manufacturera` | 4 | 6 | 923 | 51 | `csv` | 558.547 |
| `matrices_insumo_producto` | 2 | 2 | 2.089 | 2.089 | `csv` | 1.094.179 |
| `medio_ambiente_clima` | 6 | 6 | 13.765 | 1.271 | `csv` | 6.090.732 |
| `precios_ipc` | 8 | 42 | 335.644 | 6.225 | `parquet` | 1.070.351 |
| `transporte_comunicaciones` | 5 | 14 | 6.052 | 152 | `csv` | 2.852.734 |
| `turismo_servicios` | 5 | 6 | 7.227 | 95 | `csv` | 4.398.227 |
| **Total** | **115** | **244** | **700.965** | **17.567** | **13 CSV / 2 Parquet** | **97.438.758** |

## Data Dictionary & Semantic Anchors

Cada carpeta `data/familias/<familia>/` contiene `datos.csv` o `datos.parquet` (esquema formalizado en [familia_datos.schema.json](familia_datos.schema.json) y [datapackage.yaml](datapackage.yaml)),[^contrato-dp] junto con `series.csv`, `archivos.csv` y `resumen.json`. El catálogo global se publica en [familias_catalogo.csv](../resources/familias_catalogo.md) y [catalogo_wp.csv](../resources/wp_catalogo.md); las categorías válidas y reglas de agregación se documentan en [Familias Temáticas](../classifications/familias_tematicas.md), [Identificador de Serie Temporal](../variables/serie_id.md) y [Regla de Unidades Heterogéneas](../rules/unidades_heterogeneas.md).

## Operational Interaction & Example Queries

```python
import pandas as pd

ipc = pd.read_parquet("data/familias/precios_ipc/datos.parquet")
print(ipc[["serie_id", "fecha", "valor"]].head())
```

```sql
-- Top 10 series con mayor cantidad de observaciones en comercio exterior
SELECT serie_id, serie, count(*) AS obs, min(fecha) AS inicio, max(fecha) AS fin
FROM read_parquet('data/familias/comercio_exterior/datos.parquet')
GROUP BY serie_id, serie
ORDER BY obs DESC
LIMIT 10;
```

## Methodology, Scope & Biases

Consulte [fuentes y procedencia](../references/fuentes.md) y [limitaciones y advertencias](../references/limitaciones.md) sobre el muestreo acotado de 120 documentos y la detección heurística de layouts.

[^portal-ine]: Portal institucional WordPress y Nextcloud del INE Bolivia (`www.ine.gob.bo`).
[^contrato-dp]: Descriptor Frictionless Data Package v2.0 y contratos Table Schema en `datasets/`.
