---
type: Software Pipeline
title: ine_wp_scraper.py — rastreo WordPress y descarga tabular
description: Rastrea páginas y entradas de www.ine.gob.bo vía WordPress REST API, cataloga enlaces Nextcloud/WP File Download y descarga 120 hojas tabulares en round-robin.
resource: /pipeline/scripts/02_wordpress/ine_wp_scraper.py
tags:
- python
- scraping
- wordpress
- nextcloud
- raw
- ine
- "TLP:CLEAR"
generated:
  by: process:ine_wp_scraper.py/1.0
  at: '2026-11-18T19:44:21Z'
verified:
- by: process:ine_wp_scraper.py/1.0
  at: '2026-11-18T19:44:21Z'
status: stable
stale_after: '2027-06-30T00:00:00Z'
sources:
- id: wp-api-ine
  resource: https://www.ine.gob.bo/wp-json/wp/v2
  title: WordPress REST API v2 del INE Bolivia
  author: org:ine-bolivia
  last_modified: '2026-11-18T00:00:00Z'
executor:
  resource: /pipeline/scripts/02_wordpress/ine_wp_scraper.py
attester:
  resource: /pipeline/scripts/02_wordpress/ine_wp_scraper.py
x-odkn:
  labels:
    pref_label:
      es: Etapa 02 — ine_wp_scraper.py
      en: Stage 02 — ine_wp_scraper.py
  lineage:
  - relation: prov:used
    path: /api/ine_wordpress_api.md
    engine: python
    job: ine_wp_scraper.py
    repository: https://github.com/andres-chirinos/ine-data
  relations:
  - predicate: skos:related
    path: /resources/wp_catalogo.md
  - predicate: skos:related
    path: /datasets/familias_documentos_ine.md
---

# ine_wp_scraper.py — rastreo WordPress y descarga tabular

## Description & Domain Context

Etapa 02 del flujo. Recorre la REST API de WordPress del INE (`pages` y `posts`),[^wp-api-ine] extrae enlaces hacia Nextcloud (`nube.ine.gob.bo`), WP File Download (`/index.php/descarga/...`) y `wp-content/uploads`, escribe el catálogo completo en [catalogo_wp.csv](../resources/wp_catalogo.md) y descarga hojas de cálculo (`.xlsx`, `.xls`, `.ods`, `.csv`) mediante selección **round-robin por `page_slug`** para maximizar cobertura temática dentro de `--max-files`.

* **Script:** [scripts/02_wordpress/ine_wp_scraper.py](scripts/02_wordpress/ine_wp_scraper.py)
* **SHA-256:** `sha256:4e9f5f99e33d4e6f7da0cd68253ad8c6bc8d83e726edc2b985550a89127cafdd`
* **Dependencias:** [scripts/02_wordpress/requirements.txt](scripts/02_wordpress/requirements.txt)
* **Pruebas unitarias:** [scripts/02_wordpress/tests/test_ine_wp_scraper.py](scripts/02_wordpress/tests/test_ine_wp_scraper.py)
* **Salidas:** `knowledge/data/documentos/catalogo_wp.csv`, `manifiesto.csv`, `resumen_wp.json`

## Operational Interaction & Example Queries

```bash
pip install -r knowledge/pipeline/scripts/02_wordpress/requirements.txt

# Rastreo completo y descarga de hasta 120 hojas tabulares
python3 knowledge/pipeline/scripts/02_wordpress/ine_wp_scraper.py

# Vista previa sin escribir archivos
python3 knowledge/pipeline/scripts/02_wordpress/ine_wp_scraper.py --dry-run

# Reanudar descargas existentes
python3 knowledge/pipeline/scripts/02_wordpress/ine_wp_scraper.py --resume --max-files 120
```

| Opción | Efecto |
| :--- | :--- |
| `--max-posts` | Máximo de entradas recientes a escanear (`200`; `0` omite posts). |
| `--max-files` | Tope de archivos tabulares a descargar en `manifiesto.csv` (`120`). |
| `--resume` | Omite URLs ya presentes en `manifiesto.csv` con archivo local válido. |
| `--dry-run` | Rastrea API y calcula selección sin escribir en disco. |
| `--outdir` | Directorio base de salida (`knowledge/data/documentos`). |
| `--delay` | Pausa en segundos entre peticiones (`0.15`). |
| `--verbose` | Activa logging de depuración. |

## Data Dictionary & Semantic Anchors

`manifiesto.csv` registra 13 columnas por archivo descargado: `url`, `final_url`, `filename`, `relpath`, `size_bytes`, `sha256`, `content_type`, `source_page`, `source_title`, `link_text`, `page_slug`, `downloaded_at` y `status`.

## Methodology, Scope & Biases

* **Resultados de la corrida:** 463 páginas y 200 entradas escaneadas (1 fallo en `pages` `offset=464`), 2.378 enlaces catalogados y 120 archivos tabulares descargados en 120 `page_slug` distintos (111 `.xlsx` y 9 `.xls`, 42.438.809 bytes; 115 de Nextcloud y 5 de WP File Download).
* **Descartes y errores:** omitió 332 enlaces no tabulares (PDF/HTML/ZIP) y registró 23 errores HTTP (`404`/`503`) durante la ronda de descarga.
* **Sin binarios crudos en git:** los crudos descargados en `crudos/` se archivan en la etapa 05 y luego se eliminan del repositorio.

[^wp-api-ine]: WordPress REST API v2 del INE Bolivia (`www.ine.gob.bo/wp-json/wp/v2`).
