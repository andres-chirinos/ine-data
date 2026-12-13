---
type: Rule
title: "Reglas de Clasificación de Acceso a Microdatos ANDA"
description: "Criterios operativos para distinguir estudios libres (descarga directa o Redatam) frente a estudios pedibles en el catálogo ANDA del INE Bolivia."
tags:
  - rule
  - anda
  - microdatos
  - acceso
  - "TLP:CLEAR"
status: draft
generated:
  by: "antigravity/odkn-v0.4"
  at: "2026-12-13T04:20:00Z"
sources:
  - id: scraper-anda
    resource: "/pipeline/ine_anda_scraper.md"
    title: "Etapa 01: ine_anda_scraper.py"
  - id: limitaciones-ine
    resource: "/references/limitaciones.md"
    title: "Limitaciones, sesgos y advertencias de uso"
x-odkn:
  labels:
    pref_label:
      es: "Reglas de acceso a microdatos ANDA"
      en: "ANDA microdata access classification rules"
  relations:
    - predicate: skos:related
      path: /datasets/catalogo_anda_ine.md
    - predicate: skos:related
      path: /classifications/estados_acceso_anda.md
    - predicate: skos:related
      path: /variables/estado_acceso.md
---

# Reglas de Clasificación de Acceso a Microdatos ANDA

Cada estudio catalogado en [estudios.csv](../resources/anda_estudios.md) se asigna a una única categoría de [Estados de Acceso a Microdatos en ANDA INE](../classifications/estados_acceso_anda.md) según la precedencia implementada en [ine_anda_scraper.py](../pipeline/ine_anda_scraper.md):[^scraper-anda]

1. **`libre_directo` (30 estudios):** coincide con una base publicada en la bitácora libre del INE (`wp-integrate/vitacora_es/`), o expone enlace externo directo o archivo de microdatos descargable en materiales relacionados.
2. **`libre_redatam` (4 estudios):** `form_model = remote` con destino en un portal Redatam sin autenticación (`redatam.ine.gob.bo` o `datos.ine.gob.bo`).
3. **`pedible_login_publico` (24 estudios):** `form_model = public` sin descarga en bitácora; requiere cuenta gratuita en ANDA y aceptación de términos en `/get-microdata`.
4. **`pedible_solicitud_ine` (62 estudios):** `form_model = data_na`; no habilita descarga en línea y exige solicitud formal institucional al INE citando el código `idno` DDI.
5. **`pedible_licencia` (1 estudio):** `form_model = licensed` o acceso bajo autorización de terceros (DHS Program para `BOL-2008-DHS-v01`).

## Precaución sobre Bitácoras y Metadatos Públicos

El emparejamiento entre `bitacora_microdatos_ine.csv` y ANDA es heurístico por familia y año (31 de 55 entradas emparejadas; 24 cortes históricos sin ficha equivalente en ANDA).[^limitaciones-ine] Incluso en estudios `pedible_solicitud_ine`, las fichas DDI JSON y los 805 [materiales relacionados](../resources/anda_materiales.md) son de descarga pública inmediata.

[^scraper-anda]: Criterios de clasificación de acceso implementados en `pipeline/ine_anda_scraper.md`.
[^limitaciones-ine]: Advertencias sobre emparejamiento heurístico de bitácoras y cobertura en `references/limitaciones.md`.
