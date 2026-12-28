# Pipeline

Automatización reproducible en seis etapas: scraping ANDA, rastreo WordPress/Nextcloud, clasificación en familias, normalización tidy, respaldo en Internet Archive y linaje.

## Conceptos

* [ine_anda_scraper.py — catálogo ANDA y bitácoras INE](ine_anda_scraper.md) - Extrae los 121 estudios de ANDA (metadatos DDI JSON, diccionario y materiales relacionados), cruza las bitácoras libres de microdatos del INE y clasifica el acceso.
* [ine_wp_scraper.py — rastreo WordPress y descarga tabular](ine_wp_scraper.md) - Rastrea páginas y entradas de www.ine.gob.bo vía WordPress REST API, cataloga enlaces Nextcloud/WP File Download y descarga 120 hojas tabulares en round-robin.
* [ine_families.py — clasificación documental en familias INE](ine_families.md) - Clasifica los 120 documentos descargados del INE en 15 familias temáticas, excluye formularios y diccionarios sin series y genera familias_catalogo.csv.
* [ine_tidy_families.py — normalización tidy de familias INE](ine_tidy_families.md) - Lee libros XLSX con openpyxl y XLS heredados de forma nativa con xlrd, detecta layouts long/wide/category con unpivotr y genera 15 paneles tidy en CSV o Parquet (<45 MB).
* [ine_archive.py — archivo permanente y limpieza de crudos INE](ine_archive.md) - Sube o verifica los 120 documentos crudos del INE en Internet Archive (ítem ine-documentos-respaldo-20261118) o Wayback Machine, valida SHA-256 y limpia binarios locales.
* [ine_lineage.py — linaje completo en datapackage.json con datamesh-sdk](ine_lineage.md) - Construye datapackage.json con metadatos, recursos de ANDA, catálogo WordPress, familias y linaje estricto hacia respaldos permanentes validado por datamesh-sdk.
