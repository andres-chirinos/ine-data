---
type: Reference
title: Glosario estadístico e institucional del INE
description: Definiciones de acrónimos, siglas de encuestas, unidades, formatos y convenciones usadas en este bundle del INE Bolivia.
tags:
- glosario
- ine
- anda
- bolivia
- "TLP:CLEAR"
generated:
  by: process:ine_lineage.py/1.0
  at: '2026-11-18T21:30:00Z'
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
- id: portal-ine
  resource: https://www.ine.gob.bo/
  title: Portal web del INE Bolivia
  author: org:ine-bolivia
  last_modified: '2026-11-18T00:00:00Z'
x-odkn:
  labels:
    pref_label:
      es: Glosario estadístico e institucional del INE
      en: INE Bolivia statistical and institutional glossary
  relations:
  - predicate: skos:related
    path: /datasets/catalogo_anda_ine.md
  - predicate: skos:related
    path: /datasets/familias_documentos_ine.md
---

# Glosario estadístico e institucional del INE

## Catálogo ANDA y microdatos

| Término | Significado |
| :--- | :--- |
| `ANDA` | Archivo Nacional de Datos; catálogo NADA del INE para documentar censos, encuestas y registros con estándar DDI.[^anda-ine] |
| `DDI` | Data Documentation Initiative; estándar XML/JSON de metadatos estadísticos utilizado en `/metadata/export/<id>/json`. |
| `Redatam` | Sistema CELADE de consulta y procesamiento en línea de microdatos censales (`redatam.ine.gob.bo` y `datos.ine.gob.bo`). |
| `Bitácora INE` | Módulo `wp-integrate/vitacora_es/` del portal web del INE que permite descarga directa de bases de encuestas sin cuenta.[^portal-ine] |
| `libre_directo` | Estudio cuyos microdatos pueden descargarse libremente sin solicitud formal (por bitácora INE o enlace directo). |
| `libre_redatam` | Censo consultable libremente en línea mediante portal Redatam sin creación de cuenta. |
| `pedible_login_publico` | Estudio en ANDA con `form_model=public` que exige registro gratuito de usuario en ANDA. |
| `pedible_solicitud_ine` | Estudio sin microdatos en línea en ANDA (`form_model=data_na`) que requiere solicitud formal al INE. |
| `pedible_licencia` | Estudio sujeto a registro y solicitud bajo licencia externa (p. ej. DHS Program). |

## Encuestas, censos e indicadores frecuentes

| Sigla | Significado |
| :--- | :--- |
| `CPV` / `CNPV` | Censo de Población y Vivienda (1976, 1992, 2001, 2012, 2024). |
| `CA` / `CNA` | Censo Agropecuario / Censo Nacional Agropecuario (1984, 2013). |
| `EH` | Encuesta de Hogares (serie anual de condiciones de vida, pobreza e ingresos). |
| `ECE` | Encuesta Continua de Empleo (cobertura mensual y trimestral urbana y rural). |
| `EDSA` / `ENDSA` | Encuesta de Demografía y Salud / Encuesta Nacional de Demografía y Salud. |
| `ENNA` | Encuesta de Niñas, Niños y Adolescentes que realizan actividad laboral o trabajan. |
| `EPF` | Encuesta de Presupuestos Familiares. |
| `EPCVcM` | Encuesta de Prevalencia y Características de la Violencia contra las Mujeres. |
| `IPC` / `IPM` / `IPP` | Índices de Precios al Consumidor, al Por Mayor y Productor. |
| `ICC` / `IPMC` | Índice del Costo de la Construcción / Índice de Precios de Materiales de Construcción. |
| `IGAE` | Índice Global de Actividad Económica. |
| `PIB` / `MIP` / `FBKF` | Producto Interno Bruto, Matrices de Insumo-Producto y Formación Bruta de Capital Fijo. |
| `RITEX` | Régimen de Internación Temporal para Exportación. |
| `CUODE` | Clasificación por Uso o Destino Económico (comercio exterior). |

## Convenciones de este bundle

* **Fechas normalizadas:** `fecha` en las familias tabulares usa formato ISO 8601 (`AAAA-MM-DD`); los meses se representan con el primer día del mes y los trimestres con el último día del trimestre (`03-31`, `06-30`, `09-30`, `12-31`).
* **Identificador estable de serie:** `serie_id` combina la familia en mayúsculas con el slug de la etiqueta jerárquica (`FAMILIA__SLUG_SERIE`).
* **Parquet por volumen:** las familias cuyo CSV supera 45 MiB (`comercio_exterior` y `precios_ipc`) se almacenan en `datos.parquet` con compresión Zstandard (`zstd`).

[^anda-ine]: Catálogo ANDA del INE Bolivia (`anda.ine.gob.bo`).
[^portal-ine]: Portal web del INE Bolivia (`www.ine.gob.bo`).
