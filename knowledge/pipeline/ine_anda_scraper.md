---
type: Software Pipeline
title: ine_anda_scraper.py — catálogo ANDA y bitácoras INE
description: Extrae los 121 estudios de ANDA (metadatos DDI JSON, diccionario y materiales relacionados), cruza las bitácoras libres de microdatos del INE y clasifica el acceso.
tags:
- python
- scraping
- anda
- ddi
- microdatos
- ine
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
  author: Instituto Nacional de Estadística (INE)
  last_modified: '2026-11-18T00:00:00Z'
- id: vitacora-ine
  resource: https://www.ine.gob.bo/wp-integrate/vitacora_es/
  title: Bitácora de descarga libre INE
  author: Instituto Nacional de Estadística (INE)
  last_modified: '2026-11-18T00:00:00Z'
resource: scripts/01_anda/ine_anda_scraper.py
executor:
  resource: scripts/01_anda/ine_anda_scraper.py
attester:
  resource: scripts/01_anda/ine_anda_scraper.py
---

# ine_anda_scraper.py — catálogo ANDA y bitácoras INE

## Description & Domain Context

Etapa 01 del flujo. Consulta la API de búsqueda de `anda.ine.gob.bo`, descarga el DDI JSON, el conteo de variables/archivos y los materiales relacionados de cada uno de los **121 estudios**, sondea `/get-microdata` sin redirección y cruza todo el catálogo contra las **55 bases** publicadas en las bitácoras libres (`wp-integrate/vitacora_es/` y `vitacora/`).

* **Script:** [scripts/01_anda/ine_anda_scraper.py](scripts/01_anda/ine_anda_scraper.py)
* **SHA-256:** `sha256:ce5ec7656b74adf4ff6c5803a680ef2a9247d6e7b6a7a3a8320e4cecf64bc0d3`
* **Dependencias:** [scripts/01_anda/requirements.txt](scripts/01_anda/requirements.txt)
* **Pruebas unitarias:** [scripts/01_anda/test_ine_anda_scraper.py](scripts/01_anda/test_ine_anda_scraper.py)
* **Salidas:** [estudios.csv](../resources/anda_estudios.md), [materiales_relacionados.csv](../resources/anda_materiales.md), `knowledge/data/anda/bitacora_microdatos_ine.csv`, `knowledge/data/anda/resumen_anda.json`

## Operational Interaction & Example Queries

```bash
pip install -r knowledge/pipeline/scripts/01_anda/requirements.txt

# Corrida completa en knowledge/data/anda
python3 knowledge/pipeline/scripts/01_anda/ine_anda_scraper.py

# Prueba acotada sin escribir en disco
python3 knowledge/pipeline/scripts/01_anda/ine_anda_scraper.py --limit 5 --dry-run --verbose
```

| Opción | Efecto |
| :--- | :--- |
| `--outdir` | Directorio de salida (por defecto `knowledge/data/anda`). |
| `--delay` | Pausa en segundos entre estudios (por defecto `0.15`). |
| `--timeout` | Timeout de lectura HTTP en segundos (`25.0`). |
| `--limit` | Limita la cantidad de estudios de ANDA a procesar. |
| `--dry-run` | Ejecuta el mapeo sin escribir archivos en disco. |
| `--verbose` | Activa trazas de depuración. |

## Reglas de clasificación de acceso

1. **`libre_directo` (30):** coincide con la bitácora libre del INE, o expone enlace externo directo o archivo de microdatos en materiales relacionados.
2. **`libre_redatam` (4):** `form_model=remote` apuntando a un portal Redatam (`redatam.ine.gob.bo` o `datos.ine.gob.bo`).
3. **`pedible_login_publico` (24):** `form_model=public` sin descarga en bitácora; requiere cuenta gratuita en ANDA.
4. **`pedible_solicitud_ine` (62):** `form_model=data_na`; sin microdatos en línea (solicitud formal al INE).
5. **`pedible_licencia` (1):** `form_model=licensed` o acceso bajo licencia en DHS Program.

## Methodology, Scope & Biases

* **Cruce heurístico bitácora ↔ ANDA:** empareja familia de encuesta (`eh`, `edsa`, `ece`, `epf`, `enna`, `ea`, `ena`, `epcvcm`, `ocafh`) y rango de años ignorando años de factores de expansión entre paréntesis; emparejó 31 de 55 entradas de bitácora.
* **Tolerancia SSL:** desactiva verificación de cadena TLS por certificados intermedios incompletos del dominio `.gob.bo`.
