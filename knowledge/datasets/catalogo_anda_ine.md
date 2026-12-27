---
type: Dataset
title: Catálogo ANDA del INE Bolivia (121 estudios DDI)
description: Inventario completo de los 121 estudios del Archivo Nacional de Datos (ANDA) del INE Bolivia clasificados según acceso libre directo, Redatam, cuenta pública, solicitud formal o licencia externa.
resource: https://raw.githubusercontent.com/andres-chirinos/ine-data/main/data/anda/estudios.csv
tags:
- ine
- anda
- microdatos
- censos
- encuestas
- ddi
- "TLP:CLEAR"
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
  author: org:ine-bolivia
  last_modified: '2026-11-18T00:00:00Z'
- id: vitacora-ine
  resource: https://www.ine.gob.bo/wp-integrate/vitacora_es/
  title: Bitácoras de descarga libre de microdatos INE
  author: org:ine-bolivia
  last_modified: '2026-11-18T00:00:00Z'
- id: contrato-dp
  resource: /datasets/datapackage.yaml
  title: Data Package Frictionless v2.0 del bundle INE Bolivia
x-odkn:
  labels:
    pref_label:
      es: Catálogo ANDA del INE Bolivia
      en: INE Bolivia ANDA Microdata Catalog
    alt_label:
      es:
      - Archivo Nacional de Datos Bolivia
      - Catálogo de encuestas y censos INE
      en:
      - Bolivia National Data Archive Catalog
  coverage:
    temporal:
      start: '1976-01-01'
      end: '2026-12-31'
    spatial_bbox:
    - -69.64
    - -22.9
    - -57.45
    - -9.67
  metadata:
  - path: /datasets/datapackage.yaml
    sha256: 5564328eb6fdc95d379741045eb88cdf7e426e7bf8e005b110b0d242d88d690b
    standard: datapackage/2.0
    format: yaml
    license: NOASSERTION
    publisher:
      name: Instituto Nacional de Estadística (INE)
      ref: https://www.ine.gob.bo/
  - path: /datapackage.json
    sha256: 6f6fe8aff8d6bc4e4367595142696b015a7a51da4919a59a6045611ade5d3649
    standard: datapackage/2.0
    format: json
    license: NOASSERTION
  contracts:
  - path: /datasets/anda_estudios.schema.json
    sha256: 5ef13df2c10102dbe5b1e802785323caa7b9ebd57f23bd5106c3d5ff1a8c8da7
    standard: tableschema/2.0
    format: json
    title: Table Schema v2.0 de estudios.csv (21 columnas)
  - path: /datasets/anda_materiales.schema.json
    sha256: 2f66ff28246e0fce90d394bc9a35e9f3657a913411b8bd43b1b7eccb6d214ed0
    standard: tableschema/2.0
    format: json
    title: Table Schema v2.0 de materiales_relacionados.csv (9 columnas)
  - path: /datasets/anda_bitacora.schema.json
    sha256: 92de3492ca7b607c88b1f807fad769af1dacabc0f341cd5543849bff5481a6b9
    standard: tableschema/2.0
    format: json
    title: Table Schema v2.0 de bitacora_microdatos_ine.csv (6 columnas)
  distributions:
  - ref: https://raw.githubusercontent.com/andres-chirinos/ine-data/main/data/anda/estudios.csv
    sha256: 91944aeebdcecee41ec206412ae3d1dbfdd663ae1e5dbc995f66372b78133f8f
    byte_size: 482435
    media_type: text/csv
    format: csv
    title: Catálogo de 121 estudios DDI del INE
  - ref: https://raw.githubusercontent.com/andres-chirinos/ine-data/main/data/anda/materiales_relacionados.csv
    sha256: f28ab6c4f393c866e68e03d052eda987e67e04b4343fb45dcf7b2ed32b111656
    byte_size: 178363
    media_type: text/csv
    format: csv
    title: Inventario de 805 materiales relacionados en ANDA
  - ref: https://raw.githubusercontent.com/andres-chirinos/ine-data/main/data/anda/bitacora_microdatos_ine.csv
    sha256: 94367f1bddb3eafd33a4fc659e91a2fc9afd0bfd6de8a423c3c946be92629722
    byte_size: 6594
    media_type: text/csv
    format: csv
    title: Cruce de 55 bases en bitácoras públicas INE
  lineage:
  - relation: prov:wasDerivedFrom
    ref: https://anda.ine.gob.bo/index.php/api/catalog/search
    title: API de búsqueda ANDA INE
  - relation: prov:wasDerivedFrom
    ref: https://www.ine.gob.bo/wp-integrate/vitacora_es/
    title: Bitácoras de descarga libre de microdatos INE
  - relation: prov:wasGeneratedBy
    path: /pipeline/ine_anda_scraper.md
    engine: python
    job: ine_anda_scraper.py
    repository: https://github.com/andres-chirinos/ine-data
  relations:
  - predicate: dct:spatial
    ref: wd:Q750
  - predicate: skos:related
    path: /resources/anda_estudios.md
  - predicate: skos:related
    path: /resources/anda_materiales.md
  - predicate: skos:related
    path: /api/anda_nada_api.md
  - predicate: skos:related
    path: /classifications/estados_acceso_anda.md
  - predicate: skos:related
    path: /rules/acceso_microdatos_anda.md
  - predicate: skos:related
    path: /computations/resumen_acceso_anda.md
---

# Catálogo ANDA del INE Bolivia (121 estudios DDI)

## Description & Domain Context

Este dataset documenta los **121 estudios** publicados en el catálogo NADA/ANDA del INE (`anda.ine.gob.bo`),[^anda-ine] sumando **656 archivos de datos**, **42.246 variables** y **805 materiales relacionados** (cuestionarios, documentación técnica y reportes), cruzados con **55 bases** de las bitácoras públicas de descarga del portal web del INE.[^vitacora-ine] La estructura física de las tablas se formaliza en [datapackage.yaml](datapackage.yaml),[^contrato-dp] y la extracción fue realizada por [ine_anda_scraper.py](../pipeline/ine_anda_scraper.md) sobre la [API NADA de ANDA](../api/anda_nada_api.md).

### Resumen por estado de acceso y colección

| Estado de acceso | Estudios | Descripción y ruta de obtención |
| :--- | ---: | :--- |
| `libre_directo` | 30 | Descarga libre sin solicitud ni cuenta (bitácora INE `vitacora_es/`, enlace directo externo o materiales en ANDA). |
| `libre_redatam` | 4 | Consulta y tabulación en línea sin cuenta mediante portales Redatam (`redatam.ine.gob.bo` y `datos.ine.gob.bo`). |
| `pedible_login_publico` | 24 | `form_model=public` en ANDA: requiere crear una cuenta gratuita y aceptar términos de uso en la web de ANDA. |
| `pedible_solicitud_ine` | 62 | `form_model=data_na`: microdatos no publicados en línea; requieren solicitud formal dirigida al INE. |
| `pedible_licencia` | 1 | `ENCUESTA NACIONAL DE DEMOGRAFÍA Y SALUD 2008` (`BOL-2008-DHS-v01`): requiere registro gratuito y aprobación en DHS Program. |
| **Total** | **121** | **34 estudios libres / 87 estudios pedibles** |

Por colección (`repositoryid`): `ENCUESTAS` (71), `REGISTROS_ESTADISTICOS` (32), `CENSOS` (7), `INDICADORES` (5), `ESTADISTICAS_AGREGADAS` (4) y `central` (2).

## Cómo descargar los libres y solicitar los pedibles

### 1. Estudios `libre_directo` (30)

1. Consulte la columna `accion_acceso` y `vitacora_match` en [estudios.csv](../resources/anda_estudios.md).
2. Para encuestas de hogares (`EH 2012–2025`), `EDSA 2016/2023`, `ECE 2015-2019`, `EPF 2015-2016`, `ENNA 2016/2019`, `EA 2015`, `ENA 2008`, `EPCVcM 2016` y `OCAFH 2016`, ingrese a [`vitacora_es/`](https://www.ine.gob.bo/wp-integrate/vitacora_es/) y seleccione el `option_value` registrado en `bitacora_microdatos_ine.csv`.
3. Para `ENDSA 1989`, `1993-1994`, `1998`, `2003`, `EXP` y `IMP`, use la URL externa exacta en `link_da`.

### 2. Estudios `libre_redatam` (4)

Acceda sin autenticación al portal Redatam indicado en `link_da`:

* **CNPV 2001 (`id=10`):** `http://datos.ine.gob.bo/binbol/RpWebEngine.exe/Portal?BASE=CPV2001COM&lang=ESP`
* **CPV 2012 (`id=8`):** `http://datos.ine.gob.bo/binbol/RpWebEngine.exe/Portal?BASE=CPV2012COM&lang=ESP`
* **CA 2013 (`id=229`):** `https://redatam.ine.gob.bo/binbol/RpWebEngine.exe/Portal?BASE=CNA2013`
* **CPV 2024 (`id=132`):** `https://redatam.ine.gob.bo/binbol/RpWebEngine.exe/Portal?BASE=PHCCEN24ESPV1`

### 3. Estudios pedibles (`pedible_login_publico`, `pedible_solicitud_ine`, `pedible_licencia`)

* **`pedible_login_publico` (24):** cree una cuenta gratuita en `https://anda.ine.gob.bo/index.php/auth/register` y acceda a `url_get_microdata` (`https://anda.ine.gob.bo/index.php/catalog/<id>/get-microdata`). Incluye los módulos trimestrales de la `ECE 2021–2026`, `EAIMCS 2017-2018`, `EMYPES 2018`, `REGEDU` y `EPLB`.
* **`pedible_solicitud_ine` (62):** presente carta o formulario de solicitud institucional al INE citando el código `idno` DDI; los metadatos DDI JSON y los [805 materiales relacionados](../resources/anda_materiales.md) son de descarga pública inmediata desde `url_ficha`.
* **`pedible_licencia` (1):** solicite autorización en [DHS Program](https://dhsprogram.com/data/dataset/Bolivia_Standard-DHS_2008.cfm?flag=0) para `BOL-2008-DHS-v01`.

## Catálogo completo de los 121 estudios ANDA

| ID | Código DDI (`idno`) | Título | Colección | Años | Modelo | Estado de acceso | Archivos | Variables | Materiales |
| ---: | :--- | :--- | :--- | :--- | :--- | :--- | ---: | ---: | ---: |
| 8 | `BOL-INE-CPV-2012` | CENSO DE POBLACIÓN Y VIVIENDA 2012 | `CENSOS` | 2011-2014 | `remote` | `libre_redatam` | 5 | 113 | 21 |
| 10 | `BOL-INE-CNPV-2001` | CENSO NACIONAL DE POBLACIÓN Y VIVIENDA 2001 | `CENSOS` | 1998-2002 | `remote` | `libre_redatam` | 2 | 86 | 17 |
| 11 | `BOL-INE-EIH-1990-2017` | ESTADISTICAS E INDICADORES DE HIDROCARBUROS 1990-2017 | `ESTADISTICAS_AGREGADAS` | 1990-2017 | `data_na` | `pedible_solicitud_ine` | 1 | 3 | 3 |
| 13 | `BOL-1989-DHS-v01-M` | ENCUESTA NACIONAL DE DEMOGRAFÍA Y SALUD 1989 | `ENCUESTAS` | 1989-1989 | `remote` | `libre_directo` | 26 | 657 | 5 |
| 17 | `BOL-1994-DHS-v01-M` | ENCUESTA NACIONAL DE DEMOGRAFÍA Y SALUD 1993-1994 | `ENCUESTAS` | 1993-1994 | `remote` | `libre_directo` | 72 | 1.902 | 4 |
| 18 | `BOL-1998-DHS-v01-M` | ENCUESTA DE DEMOGRAFÍA Y SALUD 1998 | `ENCUESTAS` | 1998-1998 | `remote` | `libre_directo` | 37 | 1.342 | 3 |
| 19 | `BOL-INE-ENDSA-2003` | ENCUESTA NACIONAL DE DEMOGRAFÍA Y SALUD 2003 | `ENCUESTAS` | 2003-2004 | `remote` | `libre_directo` | 4 | 782 | 3 |
| 20 | `BOL-2008-DHS-v01` | ENCUESTA NACIONAL DE DEMOGRAFÍA Y SALUD 2008 | `ENCUESTAS` | 2008-2008 | `remote` | `pedible_licencia` | 40 | 2.993 | 4 |
| 21 | `BOL-INE-ENUCHCH-2009-2010` | ENCUESTA NACIONAL DE USO Y CONSUMO DE LA HOJA DE COCA EN HOGARES 2009-2010 | `ENCUESTAS` | 2009-2010 | `data_na` | `pedible_solicitud_ine` | 1 | 353 | 5 |
| 26 | `BOL-INE-EMCC-2018` | ENCUESTA TRIMESTRAL A LA MINERÍA CHICA Y COOPERATIVAS MINERAS | `ENCUESTAS` | 2018-2019 | `data_na` | `pedible_solicitud_ine` | 2 | 977 | 7 |
| 28 | `BOL-INE-EDSA-2016` | ENCUESTA DE DEMOGRAFÍA Y SALUD 2016 | `ENCUESTAS` | 2016-2016 | `public` | `libre_directo` | 8 | 2.664 | 16 |
| 33 | `BOL-INE-OCAFH-2016` | OPERATIVO DE CONSUMO DE ALIMENTOS FUERA DEL HOGAR 2016 | `ENCUESTAS` | 2016-2016 | `public` | `libre_directo` | 15 | 327 | 6 |
| 38 | `BOL-INE-EH-2014-V4` | ENCUESTA DE HOGARES 2014 | `ENCUESTAS` | 2014-2014 | `public` | `libre_directo` | 5 | 449 | 12 |
| 39 | `BOL-INE-EH-2013` | ENCUESTA DE HOGARES 2013 | `ENCUESTAS` | 2013-2014 | `public` | `libre_directo` | 5 | 465 | 8 |
| 40 | `BOL-INE-TELECOM-2014-2016` | ESTADÍSTICAS E INDICADORES DE TELECOMUNICACIONES, 2014-2016 | `central` | 2016-2016 | `data_na` | `pedible_solicitud_ine` | 1 | 5 | 2 |
| 46 | `BOL-INE-CNPV-1976` | CENSO NACIONAL DE POBLACIÓN Y VIVIENDA 1976 | `CENSOS` | 1976-1976 | `data_na` | `pedible_solicitud_ine` | 2 | 53 | 23 |
| 47 | `BOL-INE-CNPV-1992` | CENSO NACIONAL DE POBLACIÓN Y VIVIENDA 1992 | `CENSOS` | 1992-1992 | `data_na` | `pedible_solicitud_ine` | 2 | 103 | 22 |
| 51 | `BOL-INE-EH-2012` | ENCUESTA DE HOGARES 2012 | `ENCUESTAS` | 2012-2012 | `public` | `libre_directo` | 5 | 490 | 9 |
| 53 | `BOL-INE-EH-2015` | ENCUESTA DE HOGARES 2015 | `ENCUESTAS` | 2015-2016 | `public` | `libre_directo` | 5 | 455 | 8 |
| 54 | `BOL-INE-EH-2016` | ENCUESTA DE HOGARES 2016 | `ENCUESTAS` | 2016-2017 | `public` | `libre_directo` | 5 | 517 | 15 |
| 55 | `BOL-INE-EH-2017-V5` | ENCUESTA DE HOGARES 2017 | `ENCUESTAS` | 2017-2017 | `public` | `libre_directo` | 7 | 704 | 13 |
| 56 | `BOL-INE-ENNA-2016` | ENCUESTA DE NIÑAS, NIÑOS Y ADOLESCENTES QUE REALIZAN ACTIVIDAD LABORAL O TRABAJAN 2016, ENNA-2016 | `ENCUESTAS` | 2016-2017 | `public` | `libre_directo` | 1 | 212 | 16 |
| 57 | `BOL-INE-TCO-2009-2018` | TIPO DE CAMBIO OFICIAL,2009-2018 | `REGISTROS_ESTADISTICOS` | 2009-2018 | `data_na` | `pedible_solicitud_ine` | 1 | 5 | 3 |
| 58 | `BOL-INE-PARQAUTO-2014-2016` | ESTADISTICAS DEL PARQUE AUTOMOTOR, 2014-2016 | `ESTADISTICAS_AGREGADAS` | 2018-2018 | `data_na` | `pedible_solicitud_ine` | 1 | 6 | 1 |
| 60 | `BOL-INE-PPEUT-2019` | PRUEBA PILOTO DE LA ENCUESTA DE USO DEL TIEMPO 2019 | `ENCUESTAS` | 2019-2019 | `data_na` | `pedible_solicitud_ine` | 10 | 1.143 | 6 |
| 65 | `BOL-INE-ISM-1990-2017` | INDICES DEL SECTOR MINERO 1990-2017, Informes de Producción del Sector Minero 1990-2017 | `ESTADISTICAS_AGREGADAS` | 1990-2017 | `data_na` | `pedible_solicitud_ine` | 1 | 9 | 3 |
| 66 | `BOL-INE-LONGC-1991-2016` | ESTADÍSTICAS DE LONGITUD DE CAMINOS, 1991-2016 | `REGISTROS_ESTADISTICOS` | 1991-2017 | `data_na` | `pedible_solicitud_ine` | 1 | 29 | 14 |
| 68 | `BOL-INE-PRODAZ-1958-2016` | ESTADÍSTICAS PRODUCCIÓN DE AZÚCAR, 1958-2016 | `REGISTROS_ESTADISTICOS` | 2017-2017 | `data_na` | `pedible_solicitud_ine` | 1 | 8 | 0 |
| 71 | `BOL-INE-EPF-2015-2016-V6` | ENCUESTA DE PRESUPUESTOS FAMILIARES 2015-2016 | `ENCUESTAS` | 2015-2016 | `public` | `libre_directo` | 14 | 763 | 19 |
| 78 | `BOL-INE-EH-2018-V5` | ENCUESTA DE HOGARES 2018 | `ENCUESTAS` | 2018-2019 | `public` | `libre_directo` | 8 | 670 | 11 |
| 82 | `BOL-INE-ECE-2015-2019` | ENCUESTA CONTINUA DE EMPLEO, Trimestre IV 2015 - II 2019 | `ENCUESTAS` | 2015-2019 | `public` | `libre_directo` | 15 | 3.339 | 15 |
| 84 | `BOL-INE-EH-2019-V1` | ENCUESTA DE HOGARES 2019 | `ENCUESTAS` | 2019-2020 | `public` | `libre_directo` | 8 | 774 | 9 |
| 88 | `BOL-INE-EH-2020-V2` | ENCUESTA DE HOGARES 2020 | `ENCUESTAS` | 2020-2021 | `public` | `libre_directo` | 4 | 340 | 7 |
| 91 | `BOL-INE-ECE-2T2021` | ENCUESTA CONTINUA DE EMPLEO, Trimestre II 2021 | `ENCUESTAS` | 2021-2021 | `public` | `pedible_login_publico` | 2 | 180 | 11 |
| 93 | `BOL-INE-EH-2021` | ENCUESTA DE HOGARES 2021, EH 2021 | `ENCUESTAS` | 2021-2022 | `public` | `libre_directo` | 8 | 646 | 8 |
| 94 | `BOL-INE-ECE-3T2021` | ENCUESTA CONTINUA DE EMPLEO, Trimestre III 2021 | `ENCUESTAS` | 2021-2021 | `public` | `pedible_login_publico` | 1 | 121 | 10 |
| 95 | `BOL-INE-ECE-4T2021` | ENCUESTA CONTINUA DE EMPLEO, Trimestre IV 2021 | `ENCUESTAS` | 2021-2021 | `public` | `pedible_login_publico` | 1 | 121 | 10 |
| 96 | `BOL-INE-ECE-1T2022` | ENCUESTA CONTINUA DE EMPLEO, Trimestre I 2022 | `ENCUESTAS` | 2022-2022 | `public` | `pedible_login_publico` | 1 | 127 | 10 |
| 97 | `BOL-INE-ECE-2T2022` | ENCUESTA CONTINUA DE EMPLEO, Trimestre II 2022 | `ENCUESTAS` | 2022-2022 | `public` | `pedible_login_publico` | 1 | 127 | 10 |
| 98 | `BOL-INE-REGEDU-SIE-EF-2023` | ESTADÍSTICAS E INDICADORES DE EDUCACIÓN REGULAR, 2011-2021 | `REGISTROS_ESTADISTICOS` | 2022-2022 | `public` | `pedible_login_publico` | 0 | 0 | 1 |
| 99 | `IDD-BOL-INE-EPCVcM2016` | Encuesta de Prevalencia y Características de la Violencia contra las Mujeres 2016 | `ENCUESTAS` | 2016-2017 | `public` | `libre_directo` | 5 | 2.229 | 12 |
| 100 | `BOL-INE-ECE-3T2022` | ENCUESTA CONTINUA DE EMPLEO, Trimestre III 2022 | `ENCUESTAS` | 2022-2022 | `public` | `pedible_login_publico` | 1 | 127 | 10 |
| 101 | `BOL-INE-ECE-4T2022` | ENCUESTA CONTINUA DE EMPLEO, Trimestre IV 2022 | `ENCUESTAS` | 2022-2022 | `public` | `pedible_login_publico` | 1 | 127 | 10 |
| 103 | `BOL-INE-ECE-1T2023` | ENCUESTA CONTINUA DE EMPLEO, Trimestre I 2023 | `ENCUESTAS` | 2023-2023 | `public` | `pedible_login_publico` | 1 | 127 | 10 |
| 104 | `BOL-INE-ECE-2T2023` | ENCUESTA CONTINUA DE EMPLEO, Trimestre II 2023 | `ENCUESTAS` | 2023-2023 | `public` | `pedible_login_publico` | 1 | 127 | 10 |
| 105 | `BOL-INE-ECE-3T2023` | ENCUESTA CONTINUA DE EMPLEO, Trimestre III 2023 | `ENCUESTAS` | 2023-2023 | `public` | `pedible_login_publico` | 1 | 127 | 10 |
| 106 | `BOL-INE-EH-2022` | ENCUESTA DE HOGARES 2022, EH 2022 | `ENCUESTAS` | 2022-2023 | `public` | `libre_directo` | 6 | 357 | 8 |
| 107 | `BOL-INE-ECE-4T2023` | ENCUESTA CONTINUA DE EMPLEO, Trimestre IV 2023 | `central` | 2023-2023 | `public` | `pedible_login_publico` | 1 | 127 | 10 |
| 108 | `BOL-INE-EH-2023` | ENCUESTA DE HOGARES 2023, EH 2023 | `ENCUESTAS` | 2023-2024 | `public` | `libre_directo` | 6 | 406 | 9 |
| 109 | `BOL-INE-ECE-1T2024` | ENCUESTA CONTINUA DE EMPLEO, Trimestre I 2024 | `ENCUESTAS` | 2024-2024 | `public` | `pedible_login_publico` | 1 | 127 | 10 |
| 110 | `BOL-INE-ECE-2T2024` | ENCUESTA CONTINUA DE EMPLEO, Trimestre II 2024 | `ENCUESTAS` | 2024-2024 | `public` | `pedible_login_publico` | 1 | 127 | 10 |
| 119 | `BOL-INE-EDSA-2023` | ENCUESTA DE DEMOGRAFÍA Y SALUD 2023, Demography and Health Survey 2023 | `ENCUESTAS` | 2023-2023 | `public` | `libre_directo` | 9 | 3.437 | 11 |
| 131 | `BOL-INE-ECE-1T2025` | ENCUESTA CONTINUA DE EMPLEO, Trimestre I 2025 | `ENCUESTAS` | 2025-2025 | `public` | `pedible_login_publico` | 1 | 121 | 10 |
| 132 | `BOL-INE-CPV-2024` | CENSO DE POBLACIÓN Y VIVIENDA 2024 | `CENSOS` | 2021-2025 | `remote` | `libre_redatam` | 4 | 184 | 17 |
| 141 | `BOL-INE-CNA-1984` | CENSO NACIONAL AGROPECUARIO,1984 | `CENSOS` | 1978-1985 | `data_na` | `pedible_solicitud_ine` | 17 | 336 | 10 |
| 149 | `BOL-INE-EIPVEH` | ESTADÍSTICAS DE LLEGADAS Y PERNOCTACIONES DE VISITANTES A ESTABLECIMIENTOS DE HOSPEDAJE | `REGISTROS_ESTADISTICOS` | 2008-2008 | `data_na` | `pedible_solicitud_ine` | 1 | 26 | 1 |
| 163 | `BOL-INE-EH-2024` | ENCUESTA DE HOGARES 2024, EH 2024 | `ENCUESTAS` | 2024-2025 | `public` | `libre_directo` | 6 | 398 | 9 |
| 165 | `BOL-INE-EPCB` | ESTADÍSTICA DE PRODUCCIÓN DE CARNE BOVINA | `REGISTROS_ESTADISTICOS` | 2005-2005 | `data_na` | `pedible_solicitud_ine` | 1 | 14 | 1 |
| 170 | `BOL-INE-ECE-2T2025` | ENCUESTA CONTINUA DE EMPLEO, Trimestre II 2025 | `ENCUESTAS` | 2025-2025 | `public` | `pedible_login_publico` | 1 | 121 | 10 |
| 171 | `BOL-INE-EASPPG` | ESTADISTICA DE AVICULTURA CRIA Y SUBPRODUCTO DE POLLOS PARRILLEROS DE GRANJA | `REGISTROS_ESTADISTICOS` | 2005-2005 | `data_na` | `pedible_solicitud_ine` | 1 | 9 | 1 |
| 176 | `BOL-INE-EGTURE` | ESTADÍSTICAS DE GASTO TURÍSTICO RECEPTOR Y EMISOR | `REGISTROS_ESTADISTICOS` | 0-0 | `data_na` | `pedible_solicitud_ine` | 0 | 0 | 1 |
| 177 | `BOL-INE-EITFL` | ESTADÍSTICAS E INDICADORES DE TRANSPORTE FLUVIAL Y LACUSTRE | `REGISTROS_ESTADISTICOS` | 0-0 | `data_na` | `pedible_solicitud_ine` | 1 | 26 | 1 |
| 178 | `BOL-INE-EITPCH-B90` | ESTADÍSTICAS E INDICADORES DE TRANSPORTE DE PASAJEROS, CARGA E HIDROCARBUROS, (BASE 1990=100) | `REGISTROS_ESTADISTICOS` | 1990-1990 | `data_na` | `pedible_solicitud_ine` | 0 | 0 | 1 |
| 179 | `BOL-INE-EPLB` | ESTADÍSTICAS DE PRODUCCIÓN DE LECHE CRUDA BOVINA | `REGISTROS_ESTADISTICOS` | 0-0 | `public` | `pedible_login_publico` | 1 | 6 | 1 |
| 180 | `BOL-INE-EEH-2009` | ENCUESTA A ESTABLECIMIENTOS DE HOSPEDAJE, 2009 | `ENCUESTAS` | 2010-2011 | `data_na` | `pedible_solicitud_ine` | 1 | 324 | 4 |
| 181 | `BOL-INE-EET-2009` | ENCUESTA DE EMPLEO TURÍSTICO, 2009 | `ENCUESTAS` | 2010-2011 | `data_na` | `pedible_solicitud_ine` | 1 | 154 | 3 |
| 182 | `BOL-INE-EGTRE-2007` | ENCUESTA GASTO DEL TURISMO RECEPTOR Y EMISOR, 2007 | `ENCUESTAS` | 2007-2007 | `data_na` | `pedible_solicitud_ine` | 2 | 302 | 2 |
| 183 | `BOL-INE-ENA-2008` | ENCUESTA NACIONAL AGROPECUARIA,2008 | `ENCUESTAS` | 2008-2009 | `data_na` | `libre_directo` | 24 | 420 | 5 |
| 184 | `BOL-INE-EOEC-2002-2017` | ENCUESTA TRIMESTRAL DE OPINIÓN EMPRESARIAL AL COMERCIO, 2002-2017. | `ENCUESTAS` | 2002-2017 | `data_na` | `pedible_solicitud_ine` | 1 | 33 | 2 |
| 185 | `BOL-INE-EOEI-1997-2025` | ENCUESTA TRIMESTRAL DE OPINIÓN EMPRESARIAL A LA INDUSTRIA MANUFACTURERA, 1997-2025 | `ENCUESTAS` | 1997-2025 | `data_na` | `pedible_solicitud_ine` | 1 | 25 | 2 |
| 186 | `BOL-INE-EOPETUR-2009` | ENCUESTA SOBRE AGENCIAS DE VIAJES Y OPERADORES DE TURISMO,2009 | `ENCUESTAS` | 2010-2011 | `data_na` | `pedible_solicitud_ine` | 1 | 368 | 3 |
| 187 | `BOL-INE-EAEE-2004` | ENCUESTA AMPLIADA A ESTABLECIMIENTOS ECONOMICOS, 2004 | `ENCUESTAS` | 2005-2007 | `data_na` | `pedible_solicitud_ine` | 6 | 895 | 10 |
| 188 | `BOL-INE-EAIM-2000` | ENCUESTA ANUAL A LA INDUSTRIA MANUFACTURERA, 2000 | `ENCUESTAS` | 2001-2002 | `data_na` | `pedible_solicitud_ine` | 16 | 107 | 1 |
| 189 | `BOL-INE-EAIM-2001` | ENCUESTA ANUAL A LA INDUSTRIA MANUFACTURERA, 2001 | `ENCUESTAS` | 2003-2004 | `data_na` | `pedible_solicitud_ine` | 16 | 107 | 2 |
| 190 | `BOL-INE-EAIM-2006-2007` | ENCUESTA ANUAL A LA INDUSTRIA MANUFACTURERA, 2006-2007 | `ENCUESTAS` | 2008-2008 | `data_na` | `pedible_solicitud_ine` | 22 | 427 | 2 |
| 191 | `BOL-INE-EAIM-2012-2014` | ENCUESTA ANUAL A LA INDUSTRIA MANUFACTURERA, 2012 | `ENCUESTAS` | 2013-2014 | `data_na` | `pedible_solicitud_ine` | 17 | 271 | 3 |
| 192 | `BOL-INE-EAIMCS-2010` | ENCUESTA ANUAL A LA INDUSTRIA MANUFACTURERA COMERCIO Y SERVICIOS, 2010 | `ENCUESTAS` | 2011-2013 | `data_na` | `pedible_solicitud_ine` | 30 | 415 | 5 |
| 193 | `BOL-INE-ICC-B02` | ÍNDICE DEL COSTO DE LA CONSTRUCCIÓN, (BASE=2002) | `REGISTROS_ESTADISTICOS` | 0-0 | `data_na` | `pedible_solicitud_ine` | 4 | 18 | 4 |
| 194 | `BOL-INE-ICEB` | INDICADORES DE COMPETITIVIDAD DEL COMERCIO EXTERIOR DE BOLIVIA | `REGISTROS_ESTADISTICOS` | 0-0 | `data_na` | `pedible_solicitud_ine` | 1 | 133 | 1 |
| 195 | `BOL-INE-IPC-B90` | ÍNDICE DE PRECIOS AL CONSUMIDOR (BASE 1991=100) | `ENCUESTAS` | 0-0 | `data_na` | `pedible_solicitud_ine` | 0 | 0 | 3 |
| 196 | `BOL-INE-IPVIM` | INDICADORES DE PRODUCCIÓN Y VENTAS DE LA INDUSTRIA MANUFACTURERA | `ENCUESTAS` | 1990-2013 | `data_na` | `pedible_solicitud_ine` | 3 | 30 | 3 |
| 197 | `BOL-INE-MYPES-2007` | ENCUESTA A LAS MICRO Y PEQUEÑAS EMPRESAS, 2007 | `ENCUESTAS` | 2008-2008 | `data_na` | `pedible_solicitud_ine` | 6 | 95 | 3 |
| 198 | `BOL-INE-MYPES-2010` | ENCUESTA A LAS MICRO Y PEQUEÑAS EMPRESAS, 2010 | `ENCUESTAS` | 2010-2011 | `data_na` | `pedible_solicitud_ine` | 7 | 97 | 3 |
| 199 | `BOL-INE-SERBAS-B90` | ESTADÍSTICAS E INDICADORES DE SERVICIOS BÁSICOS (BASE=1990) | `REGISTROS_ESTADISTICOS` | 0-0 | `data_na` | `pedible_solicitud_ine` | 1 | 5 | 1 |
| 200 | `BOL-INE-EFLUVI` | ESTADÍSTICAS DE FLUJO DE VIAJEROS Y VISITANTES INTERNACIONALES | `REGISTROS_ESTADISTICOS` | 0-0 | `data_na` | `pedible_solicitud_ine` | 1 | 21 | 1 |
| 201 | `BOL-INE-EGTRE-2010` | ENCUESTA GASTO DEL TURISMO RECEPTOR Y EMISOR, 2010 | `ENCUESTAS` | 2007-2010 | `data_na` | `pedible_solicitud_ine` | 2 | 182 | 4 |
| 202 | `BOL-INE-EIH-B90` | ESTADÍSTICAS E INDICADORES DE HIDROCARBUROS (Base 1990=100) | `REGISTROS_ESTADISTICOS` | 1990-2017 | `data_na` | `pedible_solicitud_ine` | 1 | 20 | 1 |
| 203 | `BOL-INE-EISM-B90` | ESTADÍSTICAS E INDICADORES DEL SECTOR MINERO (BASE:1990=100) | `REGISTROS_ESTADISTICOS` | 2025-2025 | `data_na` | `pedible_solicitud_ine` | 1 | 17 | 1 |
| 204 | `BOL-INE-EITELCOM-B90` | ESTADÍSTICAS E INDICADORES DE TELECOMUNICACIONES, (BASE:1990=100) | `REGISTROS_ESTADISTICOS` | 0-0 | `data_na` | `pedible_solicitud_ine` | 1 | 5 | 1 |
| 205 | `BOL-INE-EPARQAUTO` | ESTADÍSTICAS DEL PARQUE AUTOMOTOR | `REGISTROS_ESTADISTICOS` | 0-0 | `data_na` | `pedible_solicitud_ine` | 1 | 10 | 1 |
| 206 | `BOL-INE-EAGRI` | ESTADÍSTICAS AGRÍCOLAS | `REGISTROS_ESTADISTICOS` | 0-0 | `data_na` | `pedible_solicitud_ine` | 0 | 0 | 1 |
| 207 | `BOL-INE-EPES` | ESTADÍSTICAS PECUARIAS POR ESPECIE | `REGISTROS_ESTADISTICOS` | 0-0 | `data_na` | `pedible_solicitud_ine` | 1 | 16 | 1 |
| 208 | `BOL-INE-ESUBPCBPC` | ESTADÍSTICAS DE SUBPRODUCTOS GANADEROS: PRODUCCIÓN DE CARNE BOVINA, CARNE DE CERDO, CUERO, FIBRAS Y LANA. | `REGISTROS_ESTADISTICOS` | 0-0 | `data_na` | `pedible_solicitud_ine` | 1 | 16 | 2 |
| 209 | `BOL-INE-CyNR` | ESTADÍSTICAS DE CAUDALES Y NIVELES DE RÍOS | `ENCUESTAS` | 0-0 | `data_na` | `pedible_solicitud_ine` | 1 | 6 | 2 |
| 210 | `BOL-INE-EAON` | ESTADÍSTICAS DE EVENTOS ADVERSOS DE ORIGEN NATURAL | `REGISTROS_ESTADISTICOS` | 0-0 | `data_na` | `pedible_solicitud_ine` | 1 | 11 | 3 |
| 211 | `BOL-INE-EXP` | ESTADÍSTICAS BÁSICAS DE EXPORTACIONES | `REGISTROS_ESTADISTICOS` | 0-0 | `remote` | `libre_directo` | 1 | 16 | 1 |
| 212 | `BOL-INE-IMP` | ESTADÍSTICAS DE IMPORTACIÓN DE MERCANCÍAS | `REGISTROS_ESTADISTICOS` | 0-0 | `remote` | `libre_directo` | 1 | 18 | 3 |
| 215 | `BOL-INE-PCONS` | ESTADÍSTICAS DE PERMISOS DE CONSTRUCCIÓN | `REGISTROS_ESTADISTICOS` | 0-0 | `data_na` | `pedible_solicitud_ine` | 1 | 7 | 3 |
| 218 | `BOL-INE-SCB` | ESTADÍSTICAS BÁSICAS DE SALDO COMERCIAL DE BIENES | `REGISTROS_ESTADISTICOS` | 0-0 | `data_na` | `pedible_solicitud_ine` | 0 | 0 | 1 |
| 219 | `BOL-INE-SESPRIV` | ESTADÍSTICAS E INDICADORES DE SALARIOS, REMUNERACIONES Y EMPLEO DEL SECTOR PRIVADO | `REGISTROS_ESTADISTICOS` | 0-0 | `data_na` | `pedible_solicitud_ine` | 1 | 132 | 6 |
| 220 | `BOL-INE-SESPUB-B95` | ESTADÍSTICAS E INDICADORES DE SALARIOS, REMUNERACIONES Y EMPLEO DEL SECTOR PÚBLICO (BASE: 1995=100) | `REGISTROS_ESTADISTICOS` | 0-0 | `data_na` | `pedible_solicitud_ine` | 1 | 13 | 2 |
| 221 | `BOL-INE-TyS` | ESTADÍSTICAS DE TIERRA Y SUELOS PARA USO FORESTAL | `ESTADISTICAS_AGREGADAS` | 0-0 | `data_na` | `pedible_solicitud_ine` | 3 | 15 | 1 |
| 222 | `BOL-INE-IND-COMEX` | INDICADORES DE COMERCIO EXTERIOR | `INDICADORES` | 0-0 | `data_na` | `pedible_solicitud_ine` | 0 | 0 | 5 |
| 224 | `BOL-INE-EMYPES-2018` | ENCUESTA TRIMESTRAL A LAS MICROS Y PEQUEÑAS UNIDADES ECONÓMICAS, 2018 | `ENCUESTAS` | 2018-2019 | `public` | `pedible_login_publico` | 2 | 1.369 | 5 |
| 225 | `BOL-INE-IPC-B07` | ÍNDICE DE PRECIOS AL CONSUMIDOR (BASE 2007=100) | `INDICADORES` | 0-0 | `data_na` | `pedible_solicitud_ine` | 2 | 246 | 7 |
| 226 | `BOL-INE-IPC-B16` | ÍNDICE DE PRECIOS AL CONSUMIDOR (BASE=2016) | `INDICADORES` | 0-0 | `data_na` | `pedible_solicitud_ine` | 2 | 18 | 10 |
| 227 | `BOL-INE-IPM-B16` | ÍNDICE DE PRECIOS AL POR MAYOR (BASE 2016) | `INDICADORES` | 0-0 | `data_na` | `pedible_solicitud_ine` | 0 | 0 | 7 |
| 228 | `BOL-INE-IPP-B16` | INDICE DE PRECIOS PRODUCTOR (BASE 2016) | `INDICADORES` | 0-0 | `data_na` | `pedible_solicitud_ine` | 0 | 0 | 7 |
| 229 | `BOL-INE-CA-2013` | CENSO AGROPECUARIO, 2013 | `CENSOS` | 2011-2014 | `remote` | `libre_redatam` | 36 | 984 | 13 |
| 230 | `BOL-INE-EA-2015` | ENCUESTA AGROPECUARIA,2015 | `ENCUESTAS` | 2015-2016 | `data_na` | `libre_directo` | 11 | 509 | 14 |
| 231 | `BOL-INE-ECE-TIII-2024` | ENCUESTA CONTINUA DE EMPLEO, TRIMESTRE III-2024 | `ENCUESTAS` | 2024-2024 | `public` | `pedible_login_publico` | 1 | 127 | 10 |
| 232 | `BOL-INE-ECE-TIV-2024` | ENCUESTA CONTINUA DE EMPLEO, TRIMESTRE IV-2024 | `ENCUESTAS` | 2024-2024 | `public` | `pedible_login_publico` | 1 | 121 | 10 |
| 237 | `BOL-INE-RF` | ESTADÍSTICAS DE RECURSOS FORESTALES | `REGISTROS_ESTADISTICOS` | 0-0 | `data_na` | `pedible_solicitud_ine` | 2 | 10 | 1 |
| 239 | `BOL-INE-MET` | ESTADÍSTICAS DE METEOROLOGÍA | `REGISTROS_ESTADISTICOS` | 0-0 | `data_na` | `pedible_solicitud_ine` | 1 | 19 | 4 |
| 240 | `BOL-INE-RRS` | ESTADÍSTICAS DE RECOLECCIÓN DE RESIDUOS SÓLIDOS | `REGISTROS_ESTADISTICOS` | 0-0 | `data_na` | `pedible_solicitud_ine` | 1 | 5 | 3 |
| 252 | `BOL-INE-EAIMCS-2017-2018` | ENCUESTA A LA INDUSTRIA MANUFACTURERA, COMERCIO Y SERVICIOS, 2017-2018 | `ENCUESTAS` | 2018-2019 | `public` | `pedible_login_publico` | 10 | 305 | 16 |
| 254 | `BOL-INE-ECE-3T2025` | ENCUESTA CONTINUA DE EMPLEO, Trimestre III 2025 | `ENCUESTAS` | 2025-2025 | `public` | `pedible_login_publico` | 1 | 121 | 10 |
| 255 | `BOL-INE-ENNA-2019` | ENCUESTA DE NIÑAS, NIÑOS Y ADOLESCENTES QUE REALIZAN ACTIVIDAD LABORAL O TRABAJAN 2019, ENNA 2019 | `ENCUESTAS` | 2019-2019 | `licensed` | `libre_directo` | 1 | 200 | 5 |
| 256 | `BOL-INE-EH-2025` | ENCUESTA DE HOGARES 2025, EH 2025 | `ENCUESTAS` | 2025-2026 | `public` | `libre_directo` | 7 | 493 | 8 |
| 257 | `BOL-INE-ECE-4T2025` | ENCUESTA CONTINUA DE EMPLEO, Trimestre IV 2025 | `ENCUESTAS` | 2025-2025 | `public` | `pedible_login_publico` | 1 | 121 | 10 |
| 258 | `BOL-INE-ECE-1T2026` | ENCUESTA CONTINUA DE EMPLEO, Trimestre I 2026 | `ENCUESTAS` | 2026-2026 | `public` | `pedible_login_publico` | 1 | 121 | 10 |

## Operational Interaction & Example Queries

```sql
-- Estudios de libre acceso o Redatam ordenados por cantidad de variables
SELECT id, idno, title, estado_acceso, CAST(n_variables AS INTEGER) AS variables, accion_acceso
FROM read_csv_auto('data/anda/estudios.csv')
WHERE estado_acceso IN ('libre_directo', 'libre_redatam')
ORDER BY variables DESC;
```

## Methodology, Scope & Biases

Revise [fuentes y procedencia](../references/fuentes.md), [limitaciones y advertencias](../references/limitaciones.md) y [Reglas de Clasificación de Acceso a Microdatos ANDA](../rules/acceso_microdatos_anda.md) respecto al emparejamiento de bitácoras y años `0-0`.

[^anda-ine]: Catálogo NADA/ANDA del INE Bolivia (`anda.ine.gob.bo`).
[^vitacora-ine]: Bitácoras públicas de descarga de microdatos INE (`wp-integrate/vitacora_es/`).
[^contrato-dp]: Descriptor Frictionless Data Package v2.0 y Table Schemas en `datasets/`.

