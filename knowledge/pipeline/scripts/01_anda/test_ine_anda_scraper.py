"""Pruebas unitarias para ine_anda_scraper."""

from __future__ import annotations

import ine_anda_scraper as scraper


def test_parse_ddi_metadata_extracts_fields_and_fallbacks() -> None:
    ddi = {
        "doc_desc": {
            "producers": [{"name": "INE", "role": "Publicacion"}],
        },
        "study_desc": {
            "authoring_entity": [{"name": "Instituto Nacional de Estadistica"}],
            "study_info": {
                "abstract": "  Resumen\n\ndel estudio  ",
                "geog_coverage": "Nacional\tBolivia",
                "analysis_unit": "Hogar",
            },
            "data_access": {
                "dataset_use": {
                    "conf_dec": [{"txt": "Ley 1405 confidencialidad"}],
                    "disclaimer": "Sin responsabilidad",
                }
            },
        },
    }
    meta = scraper.parse_ddi_metadata(ddi)
    assert meta["resumen"] == "Resumen del estudio"
    assert meta["cobertura"] == "Nacional Bolivia"
    assert meta["unidad_analisis"] == "Hogar"
    assert "Instituto Nacional de Estadistica" in meta["productor"]
    assert "Ley 1405" in meta["politica_acceso"]

    fallback_meta = scraper.parse_ddi_metadata({}, fallback_producer="INE Fallback")
    assert fallback_meta["productor"] == "INE Fallback"
    assert fallback_meta["resumen"] == ""


def test_parse_data_dictionary_counts_files_and_variables() -> None:
    html = """
    <table class="table table-data-files ddi-table data-dictionary">
      <tbody>
        <tr><th>Archivo</th><th>Casos</th><th>Variables</th></tr>
        <tr class="data-file-row"><td><a href="/catalog/9/data-dictionary/F1">F1</a></td><td>100</td><td>24</td></tr>
        <tr class="data-file-row"><td><a href="/catalog/9/data-dictionary/F2">F2</a></td><td>200</td><td>103</td></tr>
      </tbody>
    </table>
    """
    assert scraper.parse_data_dictionary(html) == (2, 127)
    assert scraper.parse_data_dictionary("<html><body>Sin archivos</body></html>") == (0, 0)


def test_parse_related_materials_deduplicates_and_extracts_hints() -> None:
    html = """
    <fieldset>
      <legend>Cuestionarios</legend>
      <div class="colx resource">
        <span class="resource-info" id="1006">Cuestionario V8</span>
        <a class="download btn" href="https://anda.ine.gob.bo/index.php/catalog/96/download/1006" title="CUEST.pdf">
          Descargar [PDF, 1.23 MB]
        </a>
        <div class="abstract">
          <a class="download" href="https://anda.ine.gob.bo/index.php/catalog/96/download/1006">https://anda.ine.gob.bo/index.php/catalog/96/download/1006</a>
        </div>
      </div>
    </fieldset>
    """
    mats = scraper.parse_related_materials(html, "96", "BOL-INE-ECE-1T2022", "ECE 1T2022")
    assert len(mats) == 1
    assert mats[0].material_id == "1006"
    assert mats[0].title == "Cuestionario V8"
    assert mats[0].section == "Cuestionarios"
    assert mats[0].format_hint == "PDF"
    assert mats[0].size_hint == "1.23 MB"


def test_parse_get_microdata_response_variants() -> None:
    login_probe = scraper.parse_get_microdata_response(
        200,
        {"Refresh": "0;url=https://anda.ine.gob.bo/index.php/auth/login/?destination=catalog/96/get-microdata"},
        "",
    )
    assert login_probe.redirects_to_login is True
    assert "auth/login" in login_probe.login_url

    na_probe = scraper.parse_get_microdata_response(200, {}, "<div>Data Access Not Available</div>")
    assert na_probe.data_not_available is True
    assert na_probe.redirects_to_login is False

    ext_probe = scraper.parse_get_microdata_response(
        200,
        {},
        '<div class="tab-content"><a href="https://redatam.ine.gob.bo/binbol/RpWebEngine.exe/Portal?BASE=CNA2013">Link</a></div>',
    )
    assert ext_probe.external_url.startswith("https://redatam.ine.gob.bo")


def test_vitacora_year_and_matching_rules() -> None:
    html = """
    <select id="proyecto" name="proyecto">
      <option value="32;32">Encuesta de Hogares 2012 (Factor de Expansión 2014)</option>
      <option value="28;28">Encuesta de Hogares 2012 (Factor de Expansión 2001)</option>
      <option value="4;4">Encuesta de Presupuestos familiares 1990</option>
      <option value="2;2">Encuesta Nacional de Demográfia y Salud 1994</option>
      <option value="44;42">Encuesta Continua de Empleo 4t. 2015 a 4t. 2017</option>
      <option value="36;67">Encuesta Agropecuaria 2015</option>
      <option value="21;21">Encuesta Continua de los Hogares. 2003_ 2004</option>
      <option value="19;19">Encuesta de Mejoramiento de condiciones de Vida_2002</option>
    </select>
    """
    entries = scraper.parse_vitacora_options(html, "https://www.ine.gob.bo/wp-integrate/vitacora_es/")
    assert entries[0].anio == "2012"
    assert entries[4].anio == "2015-2017"
    assert entries[6].anio == "2003-2004"
    assert entries[7].anio == "2002"

    studies = [
        {"id": "51", "idno": "BOL-INE-EH-2012", "title": "ENCUESTA DE HOGARES 2012", "form_model": "public"},
        {"id": "71", "idno": "BOL-INE-EPF-2015-2016-V6", "title": "ENCUESTA DE PRESUPUESTOS FAMILIARES 2015-2016", "form_model": "public"},
        {"id": "17", "idno": "BOL-1994-DHS-v01-M", "title": "ENCUESTA NACIONAL DE DEMOGRAFÍA Y SALUD 1993-1994", "form_model": "remote"},
        {"id": "82", "idno": "BOL-INE-ECE-2015-2019", "title": "ENCUESTA CONTINUA DE EMPLEO, Trimestre IV 2015 - II 2019", "form_model": "public"},
        {"id": "96", "idno": "BOL-INE-ECE-1T2022", "title": "ENCUESTA CONTINUA DE EMPLEO, Trimestre I 2022", "form_model": "public"},
        {"id": "229", "idno": "BOL-INE-CA-2013", "title": "CENSO AGROPECUARIO, 2013", "form_model": "remote"},
        {"id": "230", "idno": "BOL-INE-EA-2015", "title": "ENCUESTA AGROPECUARIA,2015", "form_model": "data_na"},
    ]
    matches = scraper.match_vitacora_to_anda(entries, studies)
    assert len(matches["51"]) == 2
    assert "71" not in matches
    assert matches["17"][0].option_value == "2;2"
    assert matches["82"][0].option_value == "44;42"
    assert "96" not in matches
    assert "229" not in matches
    assert matches["230"][0].option_value == "36;67"


def test_classify_study_access_all_states() -> None:
    empty_probe = scraper.MicrodataProbe(200, False, "", "", False)
    v_entry = scraper.VitacoraEntry("https://www.ine.gob.bo/wp-integrate/vitacora_es/", "59;57", "Encuesta de Hogares 2025", "2025")

    estado, _ = scraper.classify_study_access({"id": "256", "form_model": "public"}, [v_entry], empty_probe, [], 0)
    assert estado == "libre_directo"

    estado, _ = scraper.classify_study_access(
        {"id": "8", "form_model": "remote", "link_da": "http://datos.ine.gob.bo/binbol/RpWebEngine.exe/Portal?BASE=CPV2012COM"},
        [],
        empty_probe,
        [],
        0,
    )
    assert estado == "libre_redatam"

    estado, _ = scraper.classify_study_access(
        {"id": "211", "form_model": "remote", "link_da": "https://www.ine.gob.bo/index.php/estadisticas-economicas/comercio-exterior/bases-de-datos-exportaciones/"},
        [],
        empty_probe,
        [],
        0,
    )
    assert estado == "libre_directo"

    estado, _ = scraper.classify_study_access({"id": "96", "form_model": "public"}, [], empty_probe, [], 5)
    assert estado == "pedible_login_publico"

    estado, _ = scraper.classify_study_access({"id": "255", "form_model": "licensed"}, [], empty_probe, [], 5)
    assert estado == "pedible_licencia"

    estado, _ = scraper.classify_study_access(
        {"id": "20", "form_model": "remote", "link_da": "https://dhsprogram.com/data/dataset/Bolivia_Standard-DHS_2008.cfm?flag=0"},
        [],
        empty_probe,
        [],
        4,
    )
    assert estado == "pedible_licencia"

    estado, _ = scraper.classify_study_access({"id": "141", "form_model": "data_na"}, [], empty_probe, [], 10)
    assert estado == "pedible_solicitud_ine"
