# INE Bolivia — Estadísticas Oficiales, Catálogo ANDA y Explorador Editorial (ODKN v0.4)

Paquete abierto y autoexplicativo del ecosistema de datos del **Instituto Nacional de Estadística (INE) de Bolivia**, estructurado bajo **Open Knowledge Format (OKF v0.3)** y **Open Data Knowledge Network (ODKN v0.4)** ([`andres-chirinos/odkn`](https://github.com/andres-chirinos/odkn)), acompañado de un **explorador web editorial estático** (`dashboard/`) construido con **Astro 5 + Observable JS**.

- **Explorador web público (HTTPS):** [https://www.andreschirinos.com/ine-data/](https://www.andreschirinos.com/ine-data/)
- **Manifiesto ODKN publicado:** [https://www.andreschirinos.com/ine-data/knowledge/index.md](https://www.andreschirinos.com/ine-data/knowledge/index.md)

## Contenido del Paquete (`knowledge/` — `< 1 MiB`)

Los archivos tabulares voluminosos (`~109,2 MiB`, CSV en UTF-8/LF y Parquet zstd) residen en [`data/`](data/) para mantener el paquete semántico [`knowledge/`](knowledge/) ligero (`< 1 MiB`) y apto para federación remota.

* **Catálogo ANDA de microdatos ([`datasets/catalogo_anda_ine.md`](knowledge/datasets/catalogo_anda_ine.md)):** inventario de **121 estudios**, **656 archivos de datos**, **42.246 variables**, **805 materiales relacionados** y cruce con **55 bases** de las bitácoras públicas del INE (`34` estudios libres y `87` pedibles).
* **Familias de cuadros tabulares ([`datasets/familias_documentos_ine.md`](knowledge/datasets/familias_documentos_ine.md)):** **15 familias temáticas** (`115` cuadros de entrada, `241` hojas procesadas) normalizadas a paneles tidy con **`1.141.568` observaciones** y **`17.543` series** (`10.794` temporales y `6.749` transversales de 1 observación, período `1980–2026`, fecha máxima `2026-10-01`) a partir de cuadros del portal `www.ine.gob.bo`, con respaldo permanente verificable de `120` crudos en Internet Archive (`ine-documentos-respaldo-20261118`).
* **Clasificaciones y Crosswalk territorial XKOS:**
  * [`classifications/estados_acceso_anda.md`](knowledge/classifications/estados_acceso_anda.md), [`classifications/familias_tematicas.md`](knowledge/classifications/familias_tematicas.md) y [`classifications/departamentos_ine.md`](knowledge/classifications/departamentos_ine.md) (`20` etiquetas territoriales controladas).
  * [`crosswalks/ine_departamentos_a_ine_dpa.md`](knowledge/crosswalks/ine_departamentos_a_ine_dpa.md): puente `1:1` y `N:1` desde etiquetas departamentales, ciudades capitales y áreas metropolitanas (`Sucre`, `El Alto`, `Conurbación La Paz`, `Región Metropolitana Kanata`, `Conurbación Santa Cruz`, `Trinidad`, `Cobija`) hacia los códigos DPA oficiales `01`–`09` (`9.222` series unidepartamentales), más `4` agregados multidepartamentales en cardinalidad `1:0` (`141` series) y exclusión explícita de `491` series internacionales y `4` registros hidrológicos del Río Beni.
* **Reglas y cómputos sancionados (DuckDB):**
  * [`rules/acceso_microdatos_anda.md`](knowledge/rules/acceso_microdatos_anda.md), [`rules/unidades_heterogeneas.md`](knowledge/rules/unidades_heterogeneas.md) y [`rules/normalizacion_geografica_ine.md`](knowledge/rules/normalizacion_geografica_ine.md).
  * [`computations/cobertura_familias_series.md`](knowledge/computations/cobertura_familias_series.md) y [`computations/resumen_acceso_anda.md`](knowledge/computations/resumen_acceso_anda.md).
* **Sidecars ODKN Capa 2, Capa 3 y Drift:** descriptores `duckdb-tabular` v0.4 con `capabilities` en [`knowledge/.odkn/access/`](knowledge/.odkn/access/), hints `L0` no autoritativos (`TLP:CLEAR`, `has_personal_data: false`) en [`knowledge/.odkn/policy/`](knowledge/.odkn/policy/) y perfiles generados por `odkn profile` en [`knowledge/.odkn/drift/`](knowledge/.odkn/drift/).

## Explorador Web Editorial (`dashboard/`)

Disponible en vivo en **[https://www.andreschirinos.com/ine-data/](https://www.andreschirinos.com/ine-data/)**. Explorador estático sin dependencias externas en tiempo de ejecución (100 % offline), con cinco vistas de dominio y búsqueda global (`Ctrl+K`):

* **Resumen (`/`):** cifras principales dinámicas (`1.141.568` observaciones, `17.543` series, `15` familias, `115` cuadros, `121` estudios, `805` documentos), cobertura por familia, evolución histórica `1980–2026` y modalidad de acceso.
* **Series (`/series/`):** muestra estratificada y equilibrada de las `13` familias temporales (`546` series destacadas con etiquetas únicas, título completo visible, filtro por territorio/departamento y enlaces profundos `?familia=&depto=&serie=`).
* **Territorio (`/territorio/`):** mapa coroplético de los `9` departamentos de Bolivia (`9.222` series, incluyendo `Región Metropolitana Kanata` en Cochabamba), panel de detalle por departamento (`?depto=01..09`), observaciones filtradas por familia y resumen separado de `141` series multidepartamentales.
* **Catálogo (`/catalogo/`):** exploración de los `121` estudios nacionales y `805` cuestionarios/documentos públicos con fichas modales en lenguaje editorial claro.
* **Datos (`/datos/`):** vista previa filtrable y descarga directa de `8` tablas temáticas en formato CSV (incluyendo las familias transversales de 1 observación `Atención al usuario` y `Matrices de insumo-producto` con datos crudos preservados en descarga).

## Estructura del Repositorio

```text
.
├── .github/workflows/
│   ├── validate-odkn.yml         # CI: conformidad OKF v0.3 + ODKN v0.4 + pytest + Playwright E2E
│   └── deploy-pages.yml          # CI/CD: pruebas, compilación y despliegue en GitHub Pages
├── .gitattributes                # LF obligatorio para texto y marcado binario para Parquet
├── data/                         # Datos tabulares CSV (UTF-8/LF) y Parquet (~109,2 MiB)
├── knowledge/                    # Paquete ligero OKF v0.3 / ODKN v0.4 (< 1 MiB)
│   ├── index.md                  # Manifiesto OKF v0.3 + x-odkn (v0.4, prefixes, type_map, TLP:CLEAR)
│   ├── log.md                    # Bitácora cronológica del paquete
│   ├── datapackage.json          # Manifiesto de linaje completo generado por ine_lineage.py
│   ├── .odkn/                    # Sidecars access/ (v0.4), policy/ (L0) y drift/
│   ├── datasets/                 # Datasets, datapackage.yaml y Frictionless Table Schemas v2.0
│   ├── classifications/          # Vocabularios controlados (acceso ANDA, familias, departamentos)
│   ├── crosswalks/               # Crosswalk XKOS ine_departamentos_a_ine_dpa (01..09 y 1:0)
│   ├── variables/                # Variables Contract-First e índice sincronizado (odkn schema-index)
│   ├── rules/                    # Reglas metodológicas y salvaguardas analíticas
│   ├── computations/             # Cómputos reproducibles en DuckDB
│   ├── resources/                # Metadatos Contract-First de recursos tabulares
│   ├── api/                      # Contratos HTTP observados (ANDA NADA y WordPress/Nextcloud)
│   ├── pipeline/                 # Documentación y scripts en 6 etapas (01_anda..06_linaje) + tests
│   └── references/               # Glosario, fuentes de procedencia y limitaciones
├── scripts/
│   └── export_explorer_data.py   # Exportador de solo lectura (SSOT desde data/ y knowledge/)
├── tests/
│   └── test_export_explorer_data.py # Suite pytest de integridad del exportador y normalización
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

# 4. Empaquetado y verificación del bundle (antes de pytest o con PYTHONDONTWRITEBYTECODE=1)
odkn pack knowledge -o /tmp/ine-data.odkn.tar.gz
odkn verify /tmp/ine-data.odkn.tar.gz --all --min-trust discovery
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

## Desarrollo Local y Pruebas

```bash
# 1. Sincronizar dependencias Python (incluye dev para pytest y pipeline)
uv sync --frozen

# 2. Ejecutar suite completa de pruebas unitarias e integridad (pipeline + exportador)
PYTHONDONTWRITEBYTECODE=1 uv run pytest knowledge/pipeline/scripts tests -v

# 3. Instalar dependencias frontend y compilar el explorador con BASE_PATH=/ine-data/
cd dashboard
npm ci
BASE_PATH=/ine-data/ npm run build

# 4. Previsualizar localmente
npm run preview

# 5. Ejecutar suite E2E con Playwright (desde la raíz del repositorio)
cd ..
uv run --no-project --with playwright playwright install chromium
BASE_PATH=/ine-data/ uv run --no-project --with playwright python dashboard/tests/test_explorer_minimal.py
```

## Licencia y Procedencia

El paquete declara `NOASSERTION`. Las cifras estadísticas, cuestionarios y microdatos pertenecen al Instituto Nacional de Estadística (INE) del Estado Plurinacional de Bolivia. Este repositorio no redistribuye microdatos personales ni binarios crudos locales; conserva únicamente metadatos, series agregadas y punteros verificables hacia Internet Archive. Véase [`knowledge/references/fuentes.md`](knowledge/references/fuentes.md).
