---
type: Reference
title: Limitaciones, sesgos y advertencias de uso
description: Restricciones de cobertura del rastreo WordPress, acceso a microdatos ANDA y límites heurísticos de la normalización tabular.
tags:
- limitaciones
- calidad-de-datos
- advertencias
- sesgos
- "TLP:CLEAR"
generated:
  by: process:ine_lineage.py/1.0
  at: '2026-11-18T21:30:00Z'
verified:
- by: process:ine_anda_scraper.py/1.0
  at: '2026-11-18T19:41:18Z'
- by: process:ine_tidy_families.py/1.0
  at: '2026-11-18T21:19:00Z'
status: stable
stale_after: '2027-06-30T00:00:00Z'
sources:
- id: anda-ine
  resource: https://anda.ine.gob.bo/index.php
  title: Catálogo ANDA del INE Bolivia
  author: org:ine-bolivia
  last_modified: '2026-11-18T00:00:00Z'
- id: portal-ine
  resource: https://www.ine.gob.bo/
  title: Portal web del INE Bolivia
  author: org:ine-bolivia
  last_modified: '2026-11-18T00:00:00Z'
x-odkn:
  labels:
    pref_label:
      es: Limitaciones, sesgos y advertencias de uso
      en: Limitations, biases, and usage caveats
  relations:
  - predicate: skos:related
    path: /datasets/catalogo_anda_ine.md
  - predicate: skos:related
    path: /datasets/familias_documentos_ine.md
  - predicate: skos:related
    path: /rules/unidades_heterogeneas.md
---

# Limitaciones, sesgos y advertencias de uso

1. **Muestreo acotado del portal WordPress (`--max-files 120`):** el catálogo `catalogo_wp.csv` inventarió 2.378 enlaces (2.273 URLs únicas), pero la descarga de crudos se acotó a 120 archivos tabulares mediante selección round-robin por `page_slug` para garantizar diversidad temática.[^portal-ine] No constituye una descarga exhaustiva de los 1.734 enlaces Nextcloud.
2. **Errores puntuales de origen:** durante el rastreo de WordPress falló el ítem de paginación `pages` en `offset=464` (HTTP 500) y se registraron 23 errores individuales de descarga (404 en WP File Download antiguos y 503 temporales en Nextcloud), además de 332 enlaces Nextcloud que resolvieron a PDF u otros formatos no tabulares.
3. **Emparejamiento heurístico de bitácoras ANDA:** de 55 bases listadas en `bitacora_microdatos_ine.csv`, 31 se emparejaron automáticamente con estudios de ANDA por familia y año y 24 quedaron sin coincidencia directa (p. ej. cortes anuales o trimestrales históricos sin ficha equivalente en ANDA).[^anda-ine]
4. **Estudios sin descarga en línea en ANDA:** 62 de 121 estudios tienen `form_model=data_na` (`pedible_solicitud_ine`), por lo que sus microdatos requieren solicitud formal al INE aunque sus fichas DDI, diccionarios y materiales relacionados sean públicos.
5. **Clasificación y extracción heurística por hojas:** las familias se asignan por reglas sobre `page_slug`, ruta y nombre de archivo, y `ine_tidy_families.py` infiere los layouts `long`, `wide` y `category` por densidad numérica y reconocimiento de períodos. Cuadros apilados o multi-encabezado atípicos pueden requerir contraste con `archivos.csv` y `series.csv`.
6. **Unidades heterogéneas:** no todas las hojas declaran la unidad de medida en el título o subtítulo; cuando está ausente, `unidad` puede quedar vacía o tomar un valor por defecto de la familia. No agregue series de una misma familia sin verificar su `unidad` en `series.csv`, [el glosario](glosario.md) o [Regla de Unidades Heterogéneas](../rules/unidades_heterogeneas.md).
7. **Años `0` en metadatos ANDA:** algunos registros continuos o series de indicadores en ANDA reportan `year_start=0` y `year_end=0` en la API de catálogo cuando carecen de acotación temporal explícita.
8. **Verificación SSL tolerante en etapa 01:** `ine_anda_scraper.py` desactiva la verificación de cadena SSL (`verify=False`) por certificados intermedios incompletos en los subdominios del INE.
9. **Fotografía estática:** los datos reflejan el estado de `anda.ine.gob.bo` y `www.ine.gob.bo` al **18/11/2026**; actualizaciones posteriores requieren reejecutar las etapas del pipeline.

[^anda-ine]: Catálogo ANDA del INE Bolivia (`anda.ine.gob.bo`).
[^portal-ine]: Portal web institucional del INE Bolivia (`www.ine.gob.bo`).
