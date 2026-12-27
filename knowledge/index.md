---
okf_version: "0.3"
title: "Estadísticas Oficiales y Catálogo ANDA del INE Bolivia"
description: "Catálogo completo de microdatos ANDA (121 estudios DDI), inventario del portal WordPress/Nextcloud (2.378 enlaces) y 15 familias tabulares normalizadas (1.141.568 filas y 17.543 series) del Instituto Nacional de Estadística (INE) de Bolivia."
license: "NOASSERTION"
x-odkn:
  did: "did:web:datos.bo:ine-data"
  base_uri: "https://datos.bo/bundles/ine-data/"
  tlp_ceiling: "TLP:CLEAR"
  trust_policy: "gradual"
  prefixes:
    ine: "https://datos.bo/bundles/ine-data/"
    dpa: "https://datos.bo/bundles/ine-dpa/"
    obscd: "https://datos.bo/bundles/obscd/"
    dct: "http://purl.org/dc/terms/"
    dcat: "http://www.w3.org/ns/dcat#"
    skos: "http://www.w3.org/2004/02/skos/core#"
    prov: "http://www.w3.org/ns/prov#"
    wd: "https://www.wikidata.org/wiki/"
    schema: "https://schema.org/"
  type_map:
    "Tabular Resource": data
    "Software Pipeline": computation
    Classification: data
    Crosswalk: data
    Variable: generic
    Rule: generic
---

# Estadísticas Oficiales y Catálogo ANDA del INE Bolivia

Este bundle estructurado según **OKF v0.3** y **ODKN v0.3/v0.4** documenta el ecosistema de datos estadísticos del Instituto Nacional de Estadística (INE) de Bolivia en dos vertientes complementarias: el catálogo completo de **121 estudios de microdatos en ANDA** (clasificados por accesibilidad libre o pedible) y **15 familias de cuadros tabulares** extraídas del portal `www.ine.gob.bo` y normalizadas a CSV/Parquet con linaje verificable hacia Internet Archive.

## Contenidos del Bundle

* [Datasets](datasets/index.md) - Catálogo ANDA (121 estudios DDI) y 15 familias de documentos tabulares normalizados (1.141.568 filas, 17.543 series).
* [Clasificaciones](classifications/index.md) - Vocabularios controlados de estados de acceso ANDA, familias temáticas y etiquetas departamentales INE.
* [Correspondencias](crosswalks/index.md) - Tabla XKOS de correspondencia geográfica hacia los códigos departamentales `datos-bo/ine-dpa` (`01`–`09`).
* [Variables](variables/index.md) - Definiciones semánticas Contract-First enlazadas a columnas físicas (`estado_acceso`, `familia`, `serie_id`).
* [Reglas Analíticas](rules/index.md) - Reglas operativas sobre acceso a microdatos ANDA, normalización geográfica y unidades heterogéneas.
* [Cómputos](computations/index.md) - Consultas DuckDB reproducibles sobre cobertura por familia y estados de acceso ANDA.
* [Recursos tabulares](resources/index.md) - Fichas semánticas de `estudios.csv`, `materiales_relacionados.csv`, `catalogo_wp.csv` y `familias_catalogo.csv`.
* [APIs del INE y ANDA](api/index.md) - Contratos observados de `anda.ine.gob.bo`, `wp-json/wp/v2` y Nextcloud.
* [Pipeline](pipeline/index.md) - Automatización reproducible en seis etapas (ANDA, WordPress, familias, tidy, Internet Archive y linaje).
* [Referencias](references/index.md) - Glosario estadístico, fuentes de procedencia y limitaciones metodológicas.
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
| Filas totales en paneles tidy | 1.141.568 |
| Series catalogadas (10.794 temporales / 6.749 transversales) | 17.543 |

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
SELECT familia, count(*) AS series, sum(CAST(n_observaciones AS BIGINT)) AS observaciones
FROM read_csv('data/familias/catalogo_series.csv', header=true, all_varchar=true)
GROUP BY familia
ORDER BY observaciones DESC;
```

## Procedencia y licencia

Los datos pertenecen al Instituto Nacional de Estadística (INE) de Bolivia; el bundle declara `NOASSERTION` y conserva únicamente metadatos, series agregadas y punteros verificables hacia Internet Archive. Consulte [Fuentes](references/fuentes.md) para más detalle.
