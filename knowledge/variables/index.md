# Variables

Definiciones semánticas Contract-First enlazadas a columnas físicas de los contratos Frictionless en `datasets/datapackage.yaml`.

## Conceptos

* [Estado de Acceso a Microdatos (`estado_acceso`)](estado_acceso.md) - Definición semántica Contract-First del campo estado_acceso en estudios.csv vinculada a la clasificación controlada de accesibilidad ANDA.
* [Familia Temática INE (`familia`)](familia.md) - Definición semántica Contract-First del campo familia que agrupa los documentos tabulares y series normalizadas del INE Bolivia.
* [Identificador de Serie Temporal (`serie_id`)](serie_id.md) - Definición semántica Contract-First del identificador estable serie_id en los 15 paneles tidy y el catálogo consolidado de series del INE.

## Schema Index

| Resource | Column | Type | Local Variable | Relation |
| :--- | :--- | :--- | :--- | :--- |
| `anda_bitacora` | `anio` | `string` | — | — |
| `anda_bitacora` | `matched_anda_id` | `string` | — | — |
| `anda_bitacora` | `matched_anda_idno` | `string` | — | — |
| `anda_bitacora` | `nombre_base` | `string` | — | — |
| `anda_bitacora` | `option_value` | `string` | — | — |
| `anda_bitacora` | `source_url` | `string (uri)` | — | — |
| `anda_bitacora_microdatos` | `anio` | `string` | — | — |
| `anda_bitacora_microdatos` | `matched_anda_id` | `string` | — | — |
| `anda_bitacora_microdatos` | `matched_anda_idno` | `string` | — | — |
| `anda_bitacora_microdatos` | `nombre_base` | `string` | — | — |
| `anda_bitacora_microdatos` | `option_value` | `string` | — | — |
| `anda_bitacora_microdatos` | `source_url` | `string (uri)` | — | — |
| `anda_estudios` | `accion_acceso` | `string` | — | — |
| `anda_estudios` | `cobertura` | `string` | — | — |
| `anda_estudios` | `estado_acceso` | `string` | [estado_acceso.md](estado_acceso.md) | `dct:conformsTo` -> `/classifications/estados_acceso_anda.md`; `skos:exactMatch` -> `/classifications/estados_acceso_anda.md` |
| `anda_estudios` | `form_model` | `string` | — | — |
| `anda_estudios` | `id` | `string` | — | — |
| `anda_estudios` | `idno` | `string` | — | — |
| `anda_estudios` | `link_da` | `string` | — | — |
| `anda_estudios` | `n_archivos_datos` | `integer` | — | — |
| `anda_estudios` | `n_materiales` | `integer` | — | — |
| `anda_estudios` | `n_variables` | `integer` | — | — |
| `anda_estudios` | `productor` | `string` | — | — |
| `anda_estudios` | `repositoryid` | `string` | — | — |
| `anda_estudios` | `resumen` | `string` | — | — |
| `anda_estudios` | `title` | `string` | — | — |
| `anda_estudios` | `unidad_analisis` | `string` | — | — |
| `anda_estudios` | `url_ddi_json` | `string (uri)` | — | — |
| `anda_estudios` | `url_ficha` | `string (uri)` | — | — |
| `anda_estudios` | `url_get_microdata` | `string (uri)` | — | — |
| `anda_estudios` | `vitacora_match` | `string` | — | — |
| `anda_estudios` | `year_end` | `integer` | — | — |
| `anda_estudios` | `year_start` | `integer` | — | — |
| `anda_materiales` | `download_url` | `string (uri)` | — | — |
| `anda_materiales` | `format_hint` | `string` | — | — |
| `anda_materiales` | `idno` | `string` | — | — |
| `anda_materiales` | `material_id` | `string` | — | — |
| `anda_materiales` | `section` | `string` | — | — |
| `anda_materiales` | `size_hint` | `string` | — | — |
| `anda_materiales` | `study_id` | `string` | — | — |
| `anda_materiales` | `study_title` | `string` | — | — |
| `anda_materiales` | `title` | `string` | — | — |
| `anda_materiales_relacionados` | `download_url` | `string (uri)` | — | — |
| `anda_materiales_relacionados` | `format_hint` | `string` | — | — |
| `anda_materiales_relacionados` | `idno` | `string` | — | — |
| `anda_materiales_relacionados` | `material_id` | `string` | — | — |
| `anda_materiales_relacionados` | `section` | `string` | — | — |
| `anda_materiales_relacionados` | `size_hint` | `string` | — | — |
| `anda_materiales_relacionados` | `study_id` | `string` | — | — |
| `anda_materiales_relacionados` | `study_title` | `string` | — | — |
| `anda_materiales_relacionados` | `title` | `string` | — | — |
| `catalogo_series` | `familia` | `string` | — | — |
| `catalogo_series` | `n_archivos` | `integer` | — | — |
| `catalogo_series` | `n_observaciones` | `integer` | — | — |
| `catalogo_series` | `primera_fecha` | `date` | — | — |
| `catalogo_series` | `publicacion_ultima` | `date` | — | — |
| `catalogo_series` | `serie` | `string` | — | — |
| `catalogo_series` | `serie_id` | `string` | — | — |
| `catalogo_series` | `ultima_fecha` | `date` | — | — |
| `catalogo_series` | `unidad` | `string` | — | — |
| `classification` | `code` | `string` | — | — |
| `classification` | `label` | `string` | — | — |
| `classification` | `notes` | `string` | — | — |
| `classification` | `parent_code` | `string` | — | — |
| `classification` | `valid_from` | `date` | — | — |
| `classification` | `valid_to` | `date` | — | — |
| `crosswalk` | `cardinality` | `string` | — | — |
| `crosswalk` | `rule_ref` | `string` | — | — |
| `crosswalk` | `source_code` | `string` | — | — |
| `crosswalk` | `target_code` | `string` | — | — |
| `crosswalk` | `valid_from` | `date` | — | — |
| `crosswalk` | `valid_to` | `date` | — | — |
| `crosswalk` | `weight` | `number` | — | — |
| `departamentos_ine` | `code` | `string` | — | — |
| `departamentos_ine` | `label` | `string` | — | — |
| `departamentos_ine` | `notes` | `string` | — | — |
| `departamentos_ine` | `parent_code` | `string` | — | — |
| `departamentos_ine` | `valid_from` | `date` | — | — |
| `departamentos_ine` | `valid_to` | `date` | — | — |
| `estados_acceso_anda` | `code` | `string` | — | — |
| `estados_acceso_anda` | `label` | `string` | — | — |
| `estados_acceso_anda` | `notes` | `string` | — | — |
| `estados_acceso_anda` | `parent_code` | `string` | — | — |
| `estados_acceso_anda` | `valid_from` | `date` | — | — |
| `estados_acceso_anda` | `valid_to` | `date` | — | — |
| `familia_datos` | `archivo` | `string` | — | — |
| `familia_datos` | `columna` | `integer` | — | — |
| `familia_datos` | `familia` | `string` | — | — |
| `familia_datos` | `fecha` | `date` | — | — |
| `familia_datos` | `fila` | `integer` | — | — |
| `familia_datos` | `hoja` | `string` | — | — |
| `familia_datos` | `metodo` | `string` | — | — |
| `familia_datos` | `periodo` | `string` | — | — |
| `familia_datos` | `publicacion` | `date` | — | — |
| `familia_datos` | `serie` | `string` | — | — |
| `familia_datos` | `serie_id` | `string` | [serie_id.md](serie_id.md) | — |
| `familia_datos` | `unidad` | `string` | — | — |
| `familia_datos` | `valor` | `number` | — | — |
| `familias_catalogo` | `archivo` | `string` | — | — |
| `familias_catalogo` | `duplicado` | `string` | — | — |
| `familias_catalogo` | `es_formulario` | `string` | — | — |
| `familias_catalogo` | `extension` | `string` | — | — |
| `familias_catalogo` | `familia` | `string` | [familia.md](familia.md) | `dct:conformsTo` -> `/classifications/familias_tematicas.md`; `skos:exactMatch` -> `/classifications/familias_tematicas.md` |
| `familias_catalogo` | `motivo` | `string` | — | — |
| `familias_catalogo` | `page_slug` | `string` | — | — |
| `familias_catalogo` | `procesar` | `string` | — | — |
| `familias_catalogo` | `publicacion` | `date` | — | — |
| `familias_catalogo` | `relpath` | `string` | — | — |
| `familias_catalogo` | `requiere_conversion` | `string` | — | — |
| `familias_catalogo` | `sha256` | `string` | — | — |
| `familias_catalogo` | `size_bytes` | `integer` | — | — |
| `familias_catalogo` | `status_descarga` | `string` | — | — |
| `familias_tematicas` | `code` | `string` | — | — |
| `familias_tematicas` | `label` | `string` | — | — |
| `familias_tematicas` | `notes` | `string` | — | — |
| `familias_tematicas` | `parent_code` | `string` | — | — |
| `familias_tematicas` | `valid_from` | `date` | — | — |
| `familias_tematicas` | `valid_to` | `date` | — | — |
| `ine_departamentos_a_ine_dpa` | `cardinality` | `string` | — | — |
| `ine_departamentos_a_ine_dpa` | `rule_ref` | `string` | — | — |
| `ine_departamentos_a_ine_dpa` | `source_code` | `string` | — | — |
| `ine_departamentos_a_ine_dpa` | `target_code` | `string` | — | — |
| `ine_departamentos_a_ine_dpa` | `valid_from` | `date` | — | — |
| `ine_departamentos_a_ine_dpa` | `valid_to` | `date` | — | — |
| `ine_departamentos_a_ine_dpa` | `weight` | `number` | — | — |
| `wp_catalogo` | `categoria_slug` | `string` | — | — |
| `wp_catalogo` | `extension_hint` | `string` | — | — |
| `wp_catalogo` | `filename_hint` | `string` | — | — |
| `wp_catalogo` | `link_text` | `string` | — | — |
| `wp_catalogo` | `origen_tipo` | `string` | — | — |
| `wp_catalogo` | `page_id` | `integer` | — | — |
| `wp_catalogo` | `page_slug` | `string` | — | — |
| `wp_catalogo` | `page_title` | `string` | — | — |
| `wp_catalogo` | `page_url` | `string (uri)` | — | — |
| `wp_catalogo` | `url` | `string (uri)` | — | — |
| `wp_catalogo_documentos` | `categoria_slug` | `string` | — | — |
| `wp_catalogo_documentos` | `extension_hint` | `string` | — | — |
| `wp_catalogo_documentos` | `filename_hint` | `string` | — | — |
| `wp_catalogo_documentos` | `link_text` | `string` | — | — |
| `wp_catalogo_documentos` | `origen_tipo` | `string` | — | — |
| `wp_catalogo_documentos` | `page_id` | `integer` | — | — |
| `wp_catalogo_documentos` | `page_slug` | `string` | — | — |
| `wp_catalogo_documentos` | `page_title` | `string` | — | — |
| `wp_catalogo_documentos` | `page_url` | `string (uri)` | — | — |
| `wp_catalogo_documentos` | `url` | `string (uri)` | — | — |
