# Pipeline

Automatización reproducible en seis etapas: scraping ANDA, rastreo WordPress/Nextcloud, clasificación en familias, normalización tidy, respaldo en Internet Archive y linaje.

## Conceptos

* [ine_anda_scraper.py: catálogo ANDA (121 estudios DDI), materiales y cruce con bitácoras INE.](ine_anda_scraper.md)
* [ine_wp_scraper.py: rastreo WordPress REST API y descarga round-robin de 120 hojas tabulares.](ine_wp_scraper.md)
* [ine_families.py: clasificación documental en 15 familias temáticas y exclusiones.](ine_families.md)
* [ine_tidy_families.py: conversión XLS y normalización a paneles tidy en CSV y Parquet.](ine_tidy_families.md)
* [ine_archive.py: respaldo permanente en Internet Archive y limpieza de crudos locales.](ine_archive.md)
* [ine_lineage.py: construcción de datapackage.json y validación del grafo con datamesh-sdk.](ine_lineage.md)
