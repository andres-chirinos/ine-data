---
type: dcat:Dataset
title: Familias de documentos tabulares del INE Bolivia
description: Catálogo y paneles normalizados de 15 familias temáticas construidas desde 115 hojas de cálculo del portal ine.gob.bo (700.965 filas y 17.567 series).
tags:
- ine
- bolivia
- familias
- series-temporales
- parquet
- csv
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
  author: Instituto Nacional de Estadística (INE)
  last_modified: '2026-11-18T00:00:00Z'
id: familias_documentos_ine
conformsTo: https://openknowledge.org/okf/v0.2
spatial:
  country: BO
temporal:
  start: '1980-01-01T00:00:00Z'
  end: '2026-12-01T00:00:00Z'
license: NOASSERTION
---

# Familias de documentos tabulares del INE Bolivia

## Description & Domain Context

El portal WordPress del INE distribuye cuadros estadísticos oficiales en Excel (`.xlsx` y `.xls`) mediante enlaces Nextcloud y WP File Download. De **120 archivos descargados** en `manifiesto.csv`, [ine_families.py](../pipeline/ine_families.md) clasificó **115 como procesables** en **15 familias temáticas** (excluyendo 1 plantilla administrativa y 4 diccionarios sin series). Posteriormente, [ine_tidy_families.py](../pipeline/ine_tidy_families.md) extrajo **700.965 filas** y **17.567 series** con **0 errores**.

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

Cada carpeta `data/familias/<familia>/` contiene `datos.csv` o `datos.parquet` (13 columnas: `familia`, `archivo`, `hoja`, `serie_id`, `serie`, `fecha`, `periodo`, `valor`, `unidad`, `publicacion`, `metodo`, `fila`, `columna`), junto con `series.csv`, `archivos.csv` y `resumen.json`. El catálogo global se publica en [familias_catalogo.csv](../resources/familias_catalogo.md) y [catalogo_wp.csv](../resources/wp_catalogo.md).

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
