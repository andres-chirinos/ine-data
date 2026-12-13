---
type: Software Pipeline
title: ine_families.py — clasificación documental en familias INE
description: Clasifica los 120 documentos descargados del INE en 15 familias temáticas, excluye formularios y diccionarios sin series y genera familias_catalogo.csv.
resource: /pipeline/scripts/03_familias/ine_families.py
tags:
- python
- etl
- clasificacion
- familias
- ine
- "TLP:CLEAR"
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
  author: org:ine-bolivia
  last_modified: '2026-11-18T00:00:00Z'
executor:
  resource: /pipeline/scripts/03_familias/ine_families.py
attester:
  resource: /pipeline/scripts/03_familias/ine_families.py
x-odkn:
  labels:
    pref_label:
      es: Etapa 03 — ine_families.py
      en: Stage 03 — ine_families.py
  lineage:
  - relation: prov:used
    path: /resources/wp_catalogo.md
    engine: python
    job: ine_families.py
    repository: https://github.com/andres-chirinos/ine-data
  relations:
  - predicate: skos:related
    path: /resources/familias_catalogo.md
  - predicate: skos:related
    path: /classifications/familias_tematicas.md
---

# ine_families.py — clasificación documental en familias INE

## Description & Domain Context

Etapa 03 del flujo. Lee `knowledge/data/documentos/manifiesto.csv`, asigna cada hoja de cálculo descargada del portal INE[^portal-ine] a una de **15 familias temáticas** mediante reglas sobre `page_slug`, ruta, nombre de archivo, página origen y texto del enlace, detecta formularios y diccionarios de base de datos sin series y genera el catálogo de entrada [familias_catalogo.csv](../resources/familias_catalogo.md) junto con `familias_resumen.json`.

* **Script:** [scripts/03_familias/ine_families.py](scripts/03_familias/ine_families.py)
* **SHA-256:** `sha256:acc391d07cf28463fdd24f75dd0568036d78b6db719685ab67895ebec2c64e52`
* **Pruebas unitarias:** [scripts/03_familias/tests/test_ine_families.py](scripts/03_familias/tests/test_ine_families.py)
* **Etapa previa:** [ine_wp_scraper.py](ine_wp_scraper.md)

## Operational Interaction & Example Queries

```bash
# Clasificación estándar sobre knowledge/data/documentos
python3 knowledge/pipeline/scripts/03_familias/ine_families.py

# Con rutas explícitas
python3 knowledge/pipeline/scripts/03_familias/ine_families.py \
  --docs knowledge/data/documentos \
  --out knowledge/data/familias/catalogo.csv \
  --resumen knowledge/data/familias/resumen_familias.json
```

| Opción | Efecto |
| :--- | :--- |
| `--docs` | Directorio con `manifiesto.csv` (por defecto `knowledge/data/documentos`). |
| `--out` | Ruta del catálogo CSV principal (`knowledge/data/familias/catalogo.csv`). |
| `--resumen` | Ruta del resumen JSON (`knowledge/data/familias/resumen_familias.json`). |
| `--copia-catalogo` | Copia espejo en `knowledge/data/familias_catalogo.csv`. |
| `--copia-resumen` | Copia espejo en `knowledge/data/familias_resumen.json`. |
| `--incluir-duplicados` | No excluye archivos `.ods` equivalentes a un `.xlsx`. |

## Reglas de clasificación y exclusión

* **15 familias ordenadas:** `matrices_insumo_producto`, `cuentas_nacionales_pib`, `comercio_exterior`, `precios_ipc`, `empleo_remuneraciones`, `agropecuaria_produccion`, `industria_manufacturera`, `hidrocarburos_mineria`, `turismo_servicios`, `transporte_comunicaciones`, `construccion_vivienda`, `medio_ambiente_clima`, `demografia_salud_educacion`, `encuestas_sociales` y `atencion_usuario` (más fallback `estadisticas_economicas_otros`).
* **Slugs exactos de IPC:** `ciudades`, `ciudades-2`, `nacional`, `nacional-2` y `nacional-3` se asignan directamente a `precios_ipc`.
* **Exclusiones:** `PATRON_FORMULARIO` excluyó 1 plantilla (`FORMATO-INFORME-MENSUAL-EVENTUAL-2023.xlsx`); `PATRON_DICCIONARIO` excluyó 4 diccionarios de base de datos (`DICCIONARIO BD-*`) por carecer de series temporales. Resultado final: **115 procesables** de 120.

## Methodology, Scope & Biases

* La asignación de familia es **heurística por metadatos de ruta y título**; no inspecciona celdas internas de Excel.
* Las fechas de publicación se extraen con prioridad de mayor especificidad (`AAAA_MM`, rango de meses, mes + año, año único o fecha de descarga).

[^portal-ine]: Portal web institucional del INE Bolivia (`www.ine.gob.bo`).
