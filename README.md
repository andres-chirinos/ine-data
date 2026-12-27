# INE Bolivia — Estadísticas Oficiales, Catálogo ANDA y Explorador Editorial (ODKN v0.4)

Paquete abierto y autoexplicativo del ecosistema de datos del **Instituto Nacional de Estadística (INE) de Bolivia**, estructurado bajo **Open Knowledge Format (OKF v0.3)** y **Open Data Knowledge Network (ODKN v0.4)** ([`andres-chirinos/odkn`](https://github.com/andres-chirinos/odkn)), acompañado de un **explorador web editorial estático** (`dashboard/`) construido con **Astro 5 + Observable JS**.

## Contenido del Paquete (`knowledge/` — `< 1 MiB`)

Los archivos tabulares voluminosos (`~108 MiB`, CSV en UTF-8/LF y Parquet) residen en [`data/`](data/) para mantener el paquete semántico [`knowledge/`](knowledge/) ligero (`< 1 MiB`, tarball ODKN `~122 KiB`) y apto para federación remota.

* **Catálogo ANDA de microdatos ([`datasets/catalogo_anda_ine.md`](knowledge/datasets/catalogo_anda_ine.md)):** inventario de **121 estudios DDI**, **656 archivos de datos**, **42.246 variables**, **805 materiales relacionados** y cruce con **55 bases** de las bitácoras públicas del INE (`34` estudios libres y `87` pedibles).
* **Familias de cuadros tabulares ([`datasets/familias_documentos_ine.md`](knowledge/datasets/familias_documentos_ine.md)):** **15 familias temáticas** normalizadas a paneles tidy (`700.965` observaciones y `17.567` series) a partir de cuadros del portal `www.ine.gob.bo`, con respaldo permanente verificable de `120` crudos en Internet Archive (`ine-documentos-respaldo-20261118`).
* **Clasificaciones y Crosswalk territorial XKOS:**
  * [`classifications/estados_acceso_anda.md`](knowledge/classifications/estados_acceso_anda.md), [`classifications/familias_tematicas.md`](knowledge/classifications/familias_tematicas.md) y [`classifications/departamentos_ine.md`](knowledge/classifications/departamentos_ine.md).
  * [`crosswalks/ine_departamentos_a_ine_dpa.md`](knowledge/crosswalks/ine_departamentos_a_ine_dpa.md): puente `1:1` y `N:1` desde etiquetas departamentales y capitales/ciudades (`Sucre`, `El Alto`, `Trinidad`, `Cobija`) hacia los códigos DPA oficiales `01`–`09` (`dpa:codigo_departamento`).
* **Reglas y cómputos sancionados (DuckDB):**
  * [`rules/acceso_microdatos_anda.md`](knowledge/rules/acceso_microdatos_anda.md), [`rules/unidades_heterogeneas.md`](knowledge/rules/unidades_heterogeneas.md) y [`rules/normalizacion_geografica_ine.md`](knowledge/rules/normalizacion_geografica_ine.md).
  * [`computations/cobertura_familias_series.md`](knowledge/computations/cobertura_familias_series.md) y [`computations/resumen_acceso_anda.md`](knowledge/computations/resumen_acceso_anda.md).
* **Sidecars ODKN Capa 2, Capa 3 y Drift:** descriptores `duckdb-tabular` v0.4 con `capabilities` en [`knowledge/.odkn/access/`](knowledge/.odkn/access/), hints `L0` no autoritativos (`TLP:CLEAR`, `has_personal_data: false`) en [`knowledge/.odkn/policy/`](knowledge/.odkn/policy/) y perfiles generados por `odkn profile` en [`knowledge/.odkn/drift/`](knowledge/.odkn/drift/).

## Explorador Web Editorial (`dashboard/`)

Explorador estático sin dependencias externas en tiempo de ejecución (100 % offline), con cinco vistas de dominio y búsqueda global (`Ctrl+K`):

* **Resumen (`/`):** cifras principales, cobertura por las 15 familias temáticas, evolución histórica 1980–2026 y modalidad de acceso.
* **Series (`/series/`):** selector interactivo por familia e indicador histórico con serie temporal y tabla de observaciones.
* **Territorio (`/territorio/`):** mapa coroplético departamental de Bolivia (9 departamentos) y ranking interactivo por familia.
* **Catálogo (`/catalogo/`):** exploración de los 121 estudios nacionales y 805 cuestionarios/documentos con fichas modales.
* **Datos (`/datos/`):** vista previa filtrable y descarga directa de 6 tablas temáticas en formato CSV.

## Estructura del Repositorio

```text
.
├── .github/workflows/
│   ├── validate-odkn.yml         # Validación CI estricta OKF v0.3 + ODKN v0.4 + pack/verify
│   └── deploy-pages.yml          # Compilación y despliegue del explorador + knowledge/ en GitHub Pages
├── data/                         # Datos tabulares CSV (UTF-8/LF) y Parquet (108 MiB)
├── knowledge/                    # Paquete ligero OKF v0.3 / ODKN v0.4 (< 1 MiB)
│   ├── .gitattributes            # LF obligatorio para reproducibilidad y firmas DSSE
│   ├── index.md                  # Manifiesto OKF v0.3 + x-odkn (v0.4, prefixes, type_map, TLP:CLEAR)
│   ├── log.md                    # Bitácora cronológica del paquete
│   ├── datapackage.json          # Manifiesto de linaje completo generado por ine_lineage.py
│   ├── .odkn/                    # Sidecars access/ (v0.4), policy/ (L0) y drift/
│   ├── datasets/                 # Datasets, datapackage.yaml y Frictionless Table Schemas v2.0
│   ├── classifications/          # Vocabularios controlados (acceso ANDA, familias, departamentos)
│   ├── crosswalks/               # Crosswalk XKOS ine_departamentos_a_ine_dpa (01..09)
│   ├── variables/                # Variables Contract-First e índice sincronizado (odkn schema-index)
│   ├── rules/                    # Reglas metodológicas y salvaguardas analíticas
│   ├── computations/             # Cómputos reproducibles en DuckDB
│   ├── resources/                # Metadatos Contract-First de recursos tabulares
│   ├── api/                      # Contratos HTTP observados (ANDA NADA y WordPress/Nextcloud)
│   ├── pipeline/                 # Documentación y scripts en 6 etapas (01_anda..06_linaje)
│   └── references/               # Glosario, fuentes de procedencia y limitaciones
├── scripts/
│   └── export_explorer_data.py   # Exportador de solo lectura hacia dashboard/public/data/
├── dashboard/                    # Explorador editorial Astro 5 + Observable JS + tests Playwright
├── pyproject.toml                # Entorno Python gestionado con uv
└── uv.lock
```

## Validación ODKN v0.4

```bash
git clone --depth 1 https://github.com/andres-chirinos/odkn.git /tmp/odkn-ref
pip install -e /tmp/odkn-ref/usecases/odkn/python

# 1. Conformidad estricta OKF v0.3
python3 /tmp/odkn-ref/skills/okf-generate/scripts/validate.py --strict knowledge

# 2. Conformidad estricta ODKN v0.4 + crosswalks (esperado: [])
odkn validate --check-crosswalk --strict --json knowledge

# 3. Verificación del índice de variables (Contract-First)
odkn schema-index --check knowledge

# 4. Empaquetado y verificación del bundle
odkn pack knowledge -o /tmp/ine-data.odkn.tar.gz
odkn verify /tmp/ine-data.odkn.tar.gz --all --min-trust discovery

# 5. Prueba en vivo del servidor MCP
odkn mcp serve --bundle knowledge --min-trust discovery
```

## Federación (`datos-bo/bundles.yaml`)

Entrada lista para registrar este paquete en un federador ODKN (por ejemplo, `datos-bo`):

```yaml
- id: ine-data
  repo: andres-chirinos/ine-data
  ref: main
  subpath: knowledge
  max_size_mb: 50
```

## Desarrollo Local del Explorador

```bash
# 1. Sincronizar dependencias Python para el exportador de solo lectura
uv sync --frozen --no-dev

# 2. Instalar dependencias frontend y compilar el sitio estático
cd dashboard
npm ci
npm run build

# 3. Previsualizar localmente
npm run preview

# 4. Ejecutar suite end-to-end con Playwright (desde la raíz del repositorio)
cd ..
python3 dashboard/tests/test_explorer_minimal.py
```

## Licencia y Procedencia

El paquete declara `NOASSERTION`. Las cifras estadísticas, cuestionarios y microdatos pertenecen al Instituto Nacional de Estadística (INE) del Estado Plurinacional de Bolivia. Este repositorio no redistribuye microdatos personales ni binarios crudos locales; conserva únicamente metadatos, series agregadas y punteros verificables hacia Internet Archive. Véase [`knowledge/references/fuentes.md`](knowledge/references/fuentes.md).
