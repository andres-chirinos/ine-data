---
type: Software Pipeline
title: ine_archive.py — archivo permanente y limpieza de crudos INE
description: Sube o verifica los 120 documentos crudos del INE en Internet Archive (ítem ine-documentos-respaldo-20261118) o Wayback Machine, valida SHA-256 y limpia binarios locales.
resource: /pipeline/scripts/05_archivo/ine_archive.py
tags:
- python
- internet-archive
- wayback
- procedencia
- ine
- "TLP:CLEAR"
generated:
  by: process:ine_archive.py/1.0
  at: '2026-11-18T22:00:00Z'
verified:
- by: process:ine_archive.py/1.0
  at: '2026-11-18T22:00:00Z'
status: stable
stale_after: '2027-06-30T00:00:00Z'
sources:
- id: ia-respaldo-ine
  resource: https://archive.org/details/ine-documentos-respaldo-20261118
  title: Internet Archive — respaldo de documentos crudos INE Bolivia
  author: team:ine-data
  last_modified: '2026-11-18T00:00:00Z'
- id: wayback
  resource: https://web.archive.org/
  title: Internet Archive — Wayback Machine
  author: org:internet-archive
  last_modified: '2026-11-18T00:00:00Z'
executor:
  resource: /pipeline/scripts/05_archivo/ine_archive.py
attester:
  resource: /pipeline/scripts/05_archivo/ine_archive.py
x-odkn:
  labels:
    pref_label:
      es: Etapa 05 — ine_archive.py
      en: Stage 05 — ine_archive.py
  lineage:
  - relation: prov:used
    path: /pipeline/ine_wp_scraper.md
    engine: python
    job: ine_archive.py
    repository: https://github.com/andres-chirinos/ine-data
  relations:
  - predicate: skos:related
    path: /references/fuentes.md
  - predicate: skos:related
    path: /pipeline/ine_lineage.md
---

# ine_archive.py — archivo permanente y limpieza de crudos INE

## Description & Domain Context

Etapa 05 del flujo. Lee `knowledge/data/documentos/manifiesto.csv` (producido por [ine_wp_scraper.py](ine_wp_scraper.md)) y asigna a cada uno de los **120 documentos descargados** un enlace permanente verificable en `knowledge/data/documentos/archivo.csv`.

Por defecto (`--modo s3`) verifica localmente el SHA-256 de cada archivo en `crudos/` y lo sube vía la API S3 de Internet Archive al ítem público `ine-documentos-respaldo-20261118` bajo la clave `<sha256><ext>` (`https://archive.org/download/ine-documentos-respaldo-20261118/<sha256><ext>`),[^ia-respaldo-ine] validando `Content-MD5` y `ETag`, y reconfirmando opcionalmente por descarga remota con `--verify`. También soporta modos `wayback` e `hibrido`.[^wayback] Tras confirmar **120/120** registros con `status=archivado`, `--limpiar-crudos` elimina `knowledge/data/documentos/crudos/` y `knowledge/data/familias/.cache/`.

* **Script:** [scripts/05_archivo/ine_archive.py](scripts/05_archivo/ine_archive.py)
* **SHA-256:** `sha256:c4a6218ede683548b2b6738cd86ec315ed65164d939cc7ab228aaa1a84e80965`
* **Dependencias:** [scripts/05_archivo/requirements.txt](scripts/05_archivo/requirements.txt)
* **Pruebas unitarias:** [scripts/05_archivo/tests/test_ine_archive.py](scripts/05_archivo/tests/test_ine_archive.py)
* **Salida:** `knowledge/data/documentos/archivo.csv`

## Operational Interaction & Example Queries

```bash
pip install -r knowledge/pipeline/scripts/05_archivo/requirements.txt

# Vista previa sin tocar la red
python3 knowledge/pipeline/scripts/05_archivo/ine_archive.py --dry-run

# Carga en Internet Archive usando credenciales de .env, verificación SHA-256 remota y limpieza local
python3 knowledge/pipeline/scripts/05_archivo/ine_archive.py --verify --limpiar-crudos
```

| Opción | Efecto |
| :--- | :--- |
| `--docs` | Directorio con `manifiesto.csv` (por defecto `knowledge/data/documentos`). |
| `--familias` | Directorio raíz de familias (para limpiar `.cache/`). |
| `--out` | Ruta de salida de `archivo.csv` (`<docs>/archivo.csv`). |
| `--item` | Identificador del ítem público en Internet Archive (`ine-documentos-respaldo-20261118`). |
| `--modo` | Estrategia de respaldo: `s3` (por defecto), `wayback` o `hibrido`. |
| `--delay` / `--timeout` / `--retries` | Cortesía entre peticiones, timeout y reintentos ante 429/5xx. |
| `--limit` / `--force` | Limita la corrida o reprocesa URLs ya archivadas. |
| `--verify` | Descarga cada `archive_url` y valida su SHA-256 byte a byte. |
| `--limpiar-crudos` | Elimina `crudos/` y `.cache/` solo si el 100% del manifiesto quedó archivado. |
| `--dry-run` | Lista archivos pendientes sin realizar escrituras ni red. |

## Data Dictionary & Semantic Anchors

| Columna | Descripción |
| :--- | :--- |
| `url` | URL original en `nube.ine.gob.bo` o `www.ine.gob.bo`. |
| `relpath` | Ruta relativa registrada en `manifiesto.csv`. |
| `sha256` | Digest SHA-256 hexadecimal del archivo crudo. |
| `archive_url` | Enlace permanente (`https://archive.org/download/...` o `https://web.archive.org/web/...`). |
| `snapshot` | Timestamp Wayback (`AAAAMMDDhhmmss`); vacío para respaldos directos en IA. |
| `status` | `archivado`, `hash_distinto`, `no_accesible`, `fallo` o `error: …`. |
| `archived_at` | Fecha y hora UTC de registro en formato ISO 8601. |

## Methodology, Scope & Biases

* **1:1 y deduplicado:** `archivo.csv` se reescribe de forma atómica preservando exactamente el orden y la cardinalidad de `manifiesto.csv` (120 filas únicas).
* **Bloqueo de seguridad:** `--limpiar-crudos` rehúsa borrar `crudos/` o `.cache/` si cualquier fila carece de `status=archivado` o de puntero permanente válido.
* **Estado actual:** 120 de 120 archivos respaldados en `ine-documentos-respaldo-20261118`, verificados por SHA-256, y crudos locales eliminados del repositorio.

[^ia-respaldo-ine]: Ítem público `ine-documentos-respaldo-20261118` en Internet Archive.
[^wayback]: Internet Archive Wayback Machine (`web.archive.org`).
