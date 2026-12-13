# INE Bolivia — Estadísticas Oficiales y Catálogo ANDA (ODKN v0.3/v0.4)

Bundle abierto y autoexplicativo del ecosistema de datos del **Instituto Nacional de Estadística (INE) de Bolivia**, estructurado bajo el estándar **Open Knowledge Format (OKF v0.3)** y **Open Data Knowledge Network (ODKN v0.3/v0.4)** ([`andres-chirinos/odkn`](https://github.com/andres-chirinos/odkn)).

## Contenido del Bundle (`knowledge/`)

* **Catálogo ANDA de microdatos (`datasets/catalogo_anda_ine.md`):** inventario de **121 estudios DDI**, **656 archivos de datos**, **42.246 variables**, **805 materiales relacionados** y cruce con **55 bases** de las bitácoras públicas de descarga del INE (`34` estudios libres y `87` pedibles).
* **Familias de cuadros tabulares (`datasets/familias_documentos_ine.md`):** **15 familias temáticas** normalizadas a paneles tidy en CSV y Parquet (`700.965` filas y `17.567` series) a partir de `115` hojas de cálculo del portal `www.ine.gob.bo`, con respaldo permanente verificable de los `120` crudos en Internet Archive (`ine-documentos-respaldo-20261118`).
* **Contratos de Plano 0 y semántica Contract-First:**
  * `knowledge/datasets/datapackage.yaml` y siete contratos Frictionless Table Schema v2.0 (`knowledge/datasets/*.schema.json`), junto con el manifiesto de linaje completo `knowledge/datapackage.json`.
  * `knowledge/classifications/`: vocabularios controlados de estados de acceso ANDA (`estados_acceso_anda.csv`) y familias temáticas INE (`familias_tematicas.csv`).
  * `knowledge/variables/`: definiciones semánticas enlazadas determinísticamente a columnas físicas (`estado_acceso`, `familia`, `serie_id`).
  * `knowledge/rules/`: reglas metodológicas sobre acceso a microdatos ANDA y salvaguardas contra agregación de unidades heterogéneas.
* **Sidecars ODKN Capa 2 y Capa 3:** descriptores `duckdb-tabular` en `knowledge/.odkn/access/` y hints de gobernanza `L0` no autoritativos (`TLP:CLEAR`, `has_personal_data: false`) en `knowledge/.odkn/policy/`.

## Estructura del Repositorio

```text
.
├── .github/workflows/
│   └── validate-odkn.yml         # Validación CI estricta OKF v0.3 + ODKN v0.3/v0.4
├── README.md
└── knowledge/                    # Raíz del bundle OKF v0.3 / ODKN v0.3–v0.4
    ├── .gitattributes            # Finales de línea LF obligatorios para firmas DSSE
    ├── index.md                  # Manifiesto OKF v0.3 + x-odkn (did, base_uri, prefixes, type_map, TLP:CLEAR)
    ├── log.md                    # Bitácora cronológica del bundle
    ├── datapackage.json          # Manifiesto de linaje generado por ine_lineage.py
    ├── .odkn/
    │   ├── access/               # Capa 2: descriptores duckdb-tabular con max_bytes_hint
    │   └── policy/               # Capa 3: hints no autoritativos (L0, TLP:CLEAR)
    ├── datasets/                 # Datasets principales, datapackage.yaml y Table Schemas (*.schema.json)
    ├── classifications/          # Vocabularios controlados (estados_acceso_anda, familias_tematicas)
    ├── variables/                # Variables Contract-First (estado_acceso, familia, serie_id)
    ├── rules/                    # Reglas metodológicas (acceso_microdatos_anda, unidades_heterogeneas)
    ├── resources/                # Recursos tabulares del catálogo ANDA, WordPress y familias
    ├── api/                      # Contratos HTTP observados (ANDA NADA API y WordPress/Nextcloud)
    ├── pipeline/                 # Documentación y scripts reproducibles en 6 etapas (01_anda..06_linaje)
    ├── references/               # Glosario, fuentes de procedencia y limitaciones
    └── data/                     # Activos tabulares CSV/Parquet y resúmenes JSON
```

## Validación Local

```bash
git clone --depth 1 https://github.com/andres-chirinos/odkn.git /tmp/odkn-ref
pip install -e /tmp/odkn-ref/usecases/odkn/python

# Conformidad estricta OKF v0.3
python3 /tmp/odkn-ref/skills/okf-generate/scripts/validate.py --strict knowledge

# Conformidad estricta ODKN v0.3/v0.4 (esperado: [])
odkn validate knowledge --json

# Validación de enlaces Contract-First de Variables y Crosswalks (esperado: [])
odkn check-crosswalk knowledge --json
```

## Licencia y Procedencia

El bundle declara `NOASSERTION`. Las cifras estadísticas, cuestionarios y microdatos pertenecen al Instituto Nacional de Estadística (INE) del Estado Plurinacional de Bolivia. Este repositorio no redistribuye microdatos personales ni binarios crudos locales; conserva únicamente metadatos, series agregadas y punteros verificables hacia Internet Archive. Véase [`knowledge/references/fuentes.md`](knowledge/references/fuentes.md).
