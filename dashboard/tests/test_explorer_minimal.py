"""End-to-end Playwright verification for the minimalist INE Bolivia web explorer.

Tests built static output (including GitHub Pages BASE_PATH=/ine-data/ subpath),
accessibility (exact 1 <h1> per page, single-word headings/nav/tabs), zero jargon
including inside open modals, 0 duplicate /series/ options across ALL temporal families,
department filtering & deep-links, Observable JS non-leak verification, Territorio map
geometry + ?depto= deep-link + family-scoped Observaciones + Multidepartamental section,
and /datos/ non-dotted year formatting + Cuadros > 0 + cross-sectional CSV downloads.
"""

from __future__ import annotations

import http.server
import json
import os
import re
import sys
import threading
import time
import unicodedata
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from playwright.sync_api import sync_playwright

DIST_DIR = Path(__file__).resolve().parents[1] / "dist"
PUBLIC_DATA_DIR = Path(__file__).resolve().parents[1] / "public" / "data"

ROUTES = ("/", "/series/", "/territorio/", "/catalogo/", "/datos/")

EXPECTED_NAV = ["Resumen", "Series", "Territorio", "Catálogo", "Datos"]

FORBIDDEN_JARGON = (
    r"\bODKN\b",
    r"\bOKF\b",
    r"\bODCS\b",
    r"\bXKOS\b",
    r"\bPlane 0\b",
    r"\bDuckDB\b",
    r"\bSQL\b",
    r"\bine-dpa\b",
    r"\bTier 1\b",
    r"\bTier 2\b",
    r"\bTLP:CLEAR\b",
    r"\bCrosswalk",
    r"\b1:0\b",
    r"\bSHA-256\b",
    r"\bRFC-4180\b",
    r"\bParquet\b",
    r"\bJSON\b",
    r"\bunpivotr\b",
    r"\bDDI\b",
    r"\bform_model\b",
    r"\blicensed\b",
    r"\bNADA\b",
    r"\bNextcloud\b",
    r"\bWordPress\b",
    r"\bvitacora_es\b",
    r"\[IPMC_",
    r"\[IPC_",
    r"\[INDGRAL\]",
    r"\bestado_acceso\b",
    r"\bserie_id\b",
    r"\bpage_slug\b",
    r"\b[A-Za-z]+_[A-Za-z0-9_]+\b",
)


def _detect_base_path() -> str:
    env_base = os.environ.get("BASE_PATH")
    if env_base:
        norm = "/" + env_base.strip("/") + "/" if env_base.strip("/") else "/"
        return norm
    index_html = DIST_DIR / "index.html"
    if index_html.is_file():
        m = re.search(r'data-base="([^"]+)"', index_html.read_text(encoding="utf-8"))
        if m:
            raw = m.group(1)
            return raw if raw.endswith("/") else f"{raw}/"
    return "/"


def _make_handler(base_path: str):
    prefix = base_path.rstrip("/")  # "" for "/", "/ine-data" for "/ine-data/"

    class _SubpathHandler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(DIST_DIR), **kwargs)

        def do_GET(self) -> None:
            parsed = urlsplit(self.path)
            delay_vals = parse_qs(parsed.query).get("delay_ms")
            if delay_vals:
                try:
                    delay_ms = min(max(int(delay_vals[0]), 0), 2000)
                    if delay_ms > 0:
                        time.sleep(delay_ms / 1000.0)
                except ValueError:
                    pass
            super().do_GET()

        def translate_path(self, path: str) -> str:
            parsed = urlsplit(path)
            raw_path = unquote(parsed.path)
            if prefix:
                if raw_path == prefix or raw_path == f"{prefix}/":
                    rel = "/"
                elif raw_path.startswith(f"{prefix}/"):
                    rel = raw_path[len(prefix) :]
                else:
                    # Reject requests escaping the configured base path
                    return str(DIST_DIR / "__nonexistent_outside_base__")
            else:
                rel = raw_path
            return super().translate_path(rel)

        def log_message(self, format: str, *args) -> None:  # noqa: A002
            return

    return _SubpathHandler


def _norm_option_label(label: str) -> str:
    # Strip trailing observation count suffix like " (106)" before normalizing accents & punctuation
    base = re.sub(r"\s*\([\d.,]+\)\s*$", "", label.strip())
    stripped = "".join(
        ch for ch in unicodedata.normalize("NFD", base) if unicodedata.category(ch) != "Mn"
    )
    return re.sub(r"[^a-z0-9]+", " ", stripped.lower()).strip()


def _assert_single_word(label: str, context: str) -> None:
    words = label.strip().split()
    assert len(words) == 1, f"Expected single-word title for {context}, got {label!r}"


def _assert_no_jargon(text: str, context: str) -> None:
    for pattern in FORBIDDEN_JARGON:
        m = re.search(pattern, text, re.I)
        assert not m, f"Jargon {pattern!r} (matched {m.group(0)!r}) leaked in {context}"


def run_suite() -> None:
    assert (DIST_DIR / "index.html").is_file(), f"Missing built site at {DIST_DIR}"
    assert not (DIST_DIR / "conocimiento").exists(), (
        "Non-domain /conocimiento/ route must not exist"
    )

    base_path = _detect_base_path()
    territorio_data = json.loads((DIST_DIR / "data" / "territorio.json").read_text(encoding="utf-8"))

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(base_path))
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    def url_for(route: str) -> str:
        rel = route.lstrip("/")
        return f"http://127.0.0.1:{port}{base_path}{rel}"

    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            context = browser.new_context(viewport={"width": 1440, "height": 900})
            page = context.new_page()

            external_requests: list[str] = []
            failed_responses: list[str] = []

            page.on(
                "request",
                lambda req: (
                    external_requests.append(req.url)
                    if not req.url.startswith((f"http://127.0.0.1:{port}", "data:", "blob:"))
                    else None
                ),
            )
            page.on(
                "response",
                lambda res: (
                    failed_responses.append(f"{res.status} {res.url}")
                    if res.status >= 400
                    else None
                ),
            )

            # 1. Route-level audit across all 5 routes
            for route in ROUTES:
                errors: list[str] = []

                def on_console(msg, bucket=errors):
                    if msg.type == "error":
                        bucket.append(f"console: {msg.text}")

                def on_pageerror(exc, bucket=errors):
                    bucket.append(f"pageerror: {exc}")

                page.on("console", on_console)
                page.on("pageerror", on_pageerror)

                resp = page.goto(url_for(route), wait_until="networkidle")
                assert resp is not None and resp.status == 200, f"{route} returned {resp}"
                page.wait_for_timeout(700)

                nav_labels = [
                    el.inner_text().strip() for el in page.locator(".obs-nav-desktop a").all()
                ]
                assert nav_labels == EXPECTED_NAV, f"Unexpected nav on {route}: {nav_labels}"
                for lbl in nav_labels:
                    _assert_single_word(lbl, f"nav on {route}")

                # Exact 1 <h1> across the ENTIRE document (catches duplicate h1 in dialogs!)
                all_h1s = [el.inner_text().strip() for el in page.locator("h1").all()]
                assert len(all_h1s) == 1, f"Expected exact 1 <h1> on {route}, got {all_h1s}"
                _assert_single_word(all_h1s[0], f"h1 on {route}")

                h2s = [
                    el.inner_text().strip()
                    for el in page.locator("main h2").all()
                    if el.inner_text().strip()
                ]
                for heading in h2s:
                    _assert_single_word(heading, f"h2 on {route}")

                tabs = [
                    el.inner_text().strip()
                    for el in page.locator('main [role="tab"]').all()
                    if el.inner_text().strip()
                ]
                for tab_label in tabs:
                    _assert_single_word(tab_label, f"tab on {route}")

                assert page.locator("main svg").count() >= 1, f"Expected rendered SVG on {route}"
                overflow = page.evaluate("document.documentElement.scrollWidth > window.innerWidth")
                assert not overflow, f"Horizontal overflow on desktop {route}"

                body_text = page.locator("body").inner_text()
                _assert_no_jargon(body_text, f"visible page {route}")
                assert not errors, f"Runtime errors on {route}: {errors}"

                page.remove_listener("console", on_console)
                page.remove_listener("pageerror", on_pageerror)

            # 2. Global Search modal check + jargon scan + ?depto= link check
            page.goto(url_for("/"), wait_until="networkidle")
            page.click('[data-testid="global-search-open"]')
            page.fill('[data-testid="global-search-input"]', "Cochabamba")
            page.wait_for_timeout(300)
            search_dialog_text = page.locator("#global-search-dialog").inner_text()
            _assert_no_jargon(search_dialog_text, "Global Search modal")
            depto_link = page.locator('[data-testid="global-search-results"] a').first
            assert depto_link.count() == 1
            href = depto_link.get_attribute("href") or ""
            assert f"{base_path}territorio/?depto=03" in href, f"Unexpected dept href: {href}"
            page.keyboard.press("Escape")

            # 3. /series/: ALL 13 temporal families, 0 duplicate options, visible full title, dept filter, 0 OJS leaks
            page.goto(url_for("/series/"), wait_until="networkidle")
            page.wait_for_timeout(700)
            fam_values = page.evaluate(
                "() => [...document.querySelectorAll('#series-family-select option')].map(o => o.value)"
            )
            assert len(fam_values) == 13, f"Expected 13 temporal families in /series/, got {len(fam_values)}"
            assert "atencion_usuario" not in fam_values
            assert "matrices_insumo_producto" not in fam_values

            initial_vars = page.evaluate("() => window.__INE_SERIES_RUNTIME__?._variables?.size || 0")
            assert initial_vars > 0

            for slug in fam_values:
                page.select_option("#series-family-select", slug)
                page.wait_for_timeout(350)
                option_labels = page.evaluate(
                    "() => [...document.querySelectorAll('#series-item-select option')].map(o => o.textContent.trim())"
                )
                assert len(option_labels) >= 1, f"No series options for {slug}"
                assert len(set(option_labels)) == len(option_labels), (
                    f"Duplicate <option> labels in /series/ for {slug}: {option_labels}"
                )
                norm_labels = [_norm_option_label(lbl) for lbl in option_labels]
                assert len(set(norm_labels)) == len(norm_labels), (
                    f"Accent/punctuation-normalized duplicate <option> labels in /series/ for {slug}: {option_labels}"
                )
                full_title = page.locator("#series-full-title").inner_text().strip()
                assert len(full_title) >= 5, f"Missing visible full title for {slug}"
                _assert_no_jargon(full_title, f"/series/ full title ({slug})")
                _assert_no_jargon(" ".join(option_labels), f"/series/ options ({slug})")
                assert page.locator("#series-line-chart svg").count() == 1
                assert page.locator("#series-points-table tbody tr").count() >= 2

            # Verify no Observable variable leak after 13 family switches
            after_vars = page.evaluate("() => window.__INE_SERIES_RUNTIME__?._variables?.size || 0")
            assert after_vars <= initial_vars + 2, (
                f"Observable variable leak detected on /series/: {initial_vars} -> {after_vars}"
            )

            # Verify department filter on precios_ipc covers all 9 depts and filters cleanly
            page.select_option("#series-family-select", "precios_ipc")
            page.wait_for_timeout(400)
            depto_vals = page.evaluate(
                "() => [...document.querySelectorAll('#series-depto-select option')].map(o => o.value)"
            )
            for code in [f"{i:02d}" for i in range(1, 10)]:
                assert code in depto_vals, f"Missing dept {code} in precios_ipc filter: {depto_vals}"
            page.select_option("#series-depto-select", "03")
            page.wait_for_timeout(400)
            cbb_opts = page.evaluate(
                "() => [...document.querySelectorAll('#series-item-select option')].map(o => o.textContent.trim())"
            )
            assert len(cbb_opts) >= 1 and all(lbl.startswith("Cochabamba") for lbl in cbb_opts)

            # Verify ?familia=&depto= deep-link on /series/
            page.goto(url_for("/series/?familia=precios_ipc&depto=02"), wait_until="networkidle")
            page.wait_for_timeout(500)
            assert page.locator("#series-depto-select").input_value() == "02"
            assert "La Paz" in page.locator("#series-meta").inner_text()

            # 4. /territorio/: map geometry, Multidepartamental, ?depto=03 deep-link, family-scoped Observaciones, 0 OJS leaks
            page.goto(url_for("/territorio/?depto=03"), wait_until="networkidle")
            page.wait_for_timeout(700)
            map_svg_count = page.locator("#territorio-map-chart svg").count()
            assert 1 <= map_svg_count <= 2, f"Expected map (+ optional legend) SVG, got {map_svg_count}"
            valid_boxes = page.evaluate(
                """() => {
                    const paths = [...document.querySelectorAll('#territorio-map-chart svg path')];
                    const boxes = new Set();
                    for (const p of paths) {
                        const b = p.getBBox();
                        if (b.width > 0 && b.height > 0) {
                            boxes.add(`${Math.round(b.x)}:${Math.round(b.y)}:${Math.round(b.width)}:${Math.round(b.height)}`);
                        }
                    }
                    return boxes.size;
                }"""
            )
            assert valid_boxes >= 9, f"Expected >= 9 non-empty dept polygons, got {valid_boxes}"

            # Deep-link ?depto=03 opens detail panel for Cochabamba (1.314 series incl. Kanata)
            detail_panel = page.locator('[data-testid="territorio-detail-panel"]')
            assert detail_panel.is_visible(), "Expected ?depto=03 detail panel to be visible"
            detail_text = detail_panel.inner_text()
            assert "Cochabamba" in detail_text and "1.314" in detail_text

            # Multidepartamental section visible with 141 series
            multi_text = page.locator('[data-testid="territorio-multi-panel"]').inner_text()
            assert "Multidepartamental" in multi_text and "141" in multi_text

            # Family filter updates Observaciones to family-scoped values (NOT global!)
            t_vars_before = page.evaluate(
                "() => (window.__INE_TERRITORIO_RUNTIMES__?.mapRuntime?._variables?.size || 0) + "
                "(window.__INE_TERRITORIO_RUNTIMES__?.barRuntime?._variables?.size || 0)"
            )
            page.select_option("#territorio-family-select", "cuentas_nacionales_pib")
            page.wait_for_timeout(500)
            table_rows = page.evaluate(
                """() => [...document.querySelectorAll('#territorio-table tbody tr')].map(tr =>
                    [...tr.cells].map(td => td.textContent.trim())
                )"""
            )
            assert len(table_rows) == 9
            by_dep = {r[0]: r for r in table_rows}
            # La Paz has 0 series and MUST have 0 observations in cuentas_nacionales_pib
            assert by_dep["La Paz"][2] == "0" and by_dep["La Paz"][3] == "0", (
                f"Expected family-scoped 0 obs for La Paz, got {by_dep['La Paz']}"
            )
            # Chuquisaca observations must match por_familia_obs['cuentas_nacionales_pib']
            chq_expected_obs = next(
                d["por_familia_obs"]["cuentas_nacionales_pib"]
                for d in territorio_data["departamentos"]
                if d["codigo"] == "01"
            )
            chq_rendered = int(by_dep["Chuquisaca"][3].replace(".", ""))
            assert chq_rendered == chq_expected_obs

            # Switch family again and confirm no OJS variable leak
            page.select_option("#territorio-family-select", "precios_ipc")
            page.wait_for_timeout(400)
            page.select_option("#territorio-family-select", "__all__")
            page.wait_for_timeout(400)
            t_vars_after = page.evaluate(
                "() => (window.__INE_TERRITORIO_RUNTIMES__?.mapRuntime?._variables?.size || 0) + "
                "(window.__INE_TERRITORIO_RUNTIMES__?.barRuntime?._variables?.size || 0)"
            )
            assert t_vars_after <= t_vars_before + 2, (
                f"Observable variable leak detected on /territorio/: {t_vars_before} -> {t_vars_after}"
            )

            # 5. /catalogo/: open modals for formerly-DDI study AND BOL-INE-ENNA-2019 (formerly licensed)
            page.goto(url_for("/catalogo/"), wait_until="networkidle")
            page.wait_for_timeout(700)
            # Filter to pedible (includes all 62 formerly-DDI studies) and inspect first modal
            page.select_option("#cat-access-filter", "pedible")
            page.wait_for_timeout(300)
            page.locator("#cat-table-container tbody tr").first.click()
            page.wait_for_timeout(300)
            assert page.locator('[data-testid="cat-detail-dialog"][open]').count() == 1
            modal_text_ddi = page.locator("#cat-detail-dialog").inner_text()
            _assert_no_jargon(modal_text_ddi, "/catalogo/ pedible study detail modal")
            page.keyboard.press("Escape")

            # Specifically inspect BOL-INE-ENNA-2019 (formerly form_model='licensed')
            page.select_option("#cat-access-filter", "todos")
            page.fill("#cat-search-input", "BOL-INE-ENNA-2019")
            page.wait_for_timeout(300)
            assert page.locator("#cat-table-container tbody tr").count() == 1
            page.locator("#cat-table-container tbody tr").first.click()
            page.wait_for_timeout(300)
            modal_text_lic = page.locator("#cat-detail-dialog").inner_text()
            _assert_no_jargon(modal_text_lic, "/catalogo/ BOL-INE-ENNA-2019 modal")
            page.keyboard.press("Escape")

            # Materiales tab: zero snake_case filenames
            page.fill("#cat-search-input", "")
            page.click('[data-testid="cat-tab-materiales"]')
            page.wait_for_timeout(400)
            mat_text = page.locator("#cat-table-container").inner_text()
            assert page.locator("#cat-table-container tbody tr").count() >= 1
            _assert_no_jargon(mat_text, "/catalogo/ Materiales table")

            # 6. /datos/: non-dotted years, Cuadros > 0 for all 15 families, cross-sectional CSV downloads, modal jargon
            page.goto(url_for("/datos/"), wait_until="networkidle")
            page.wait_for_timeout(700)
            assert page.locator("#datos-table-select option").count() == 8
            fam_rows = page.evaluate(
                """() => [...document.querySelectorAll('#datos-table-container tbody tr')].map(tr =>
                    [...tr.cells].map(td => td.textContent.trim())
                )"""
            )
            assert len(fam_rows) == 15
            for r in fam_rows:
                cuadros = int(r[4].replace(".", ""))
                inicio, fin = r[5], r[6]
                assert cuadros > 0, f"Expected Cuadros > 0 for {r[0]}, got {r[4]}"
                assert "." not in inicio and "." not in fin, f"Year formatted with dot in {r}"
                assert re.fullmatch(r"\d{4}", inicio) and re.fullmatch(r"\d{4}", fin), (
                    f"Expected 4-digit years, got {inicio}, {fin}"
                )

            # Check bitacora_descargas: non-dotted Año, preserved multi-year ranges, and humanized Base names
            page.select_option("#datos-table-select", "bitacora_descargas")
            page.wait_for_timeout(400)
            bit_text = page.locator("#datos-table-container").inner_text()
            assert not re.search(r"\b[12]\.\d{3}\b", bit_text), f"Dotted year in bitacora_descargas: {bit_text[:200]}"
            bit_years = page.evaluate(
                "() => [...document.querySelectorAll('#datos-table-container tbody tr')].map(tr => tr.cells[1]?.textContent.trim())"
            )
            assert "2015-2017" in bit_years, f"Multi-year range '2015-2017' truncated in bitacora_descargas: {bit_years}"
            assert "2015-2016" in bit_years, f"Multi-year range '2015-2016' truncated in bitacora_descargas: {bit_years}"
            assert "2003-2004" in bit_years, f"Multi-year range '2003-2004' truncated in bitacora_descargas: {bit_years}"
            _assert_no_jargon(bit_text, "/datos/ bitacora_descargas preview")

            # Check cross-sectional families are browsable and downloadable in /datos/
            for cslug in ("atencion_usuario", "matrices_insumo_producto"):
                page.select_option("#datos-table-select", cslug)
                page.wait_for_timeout(400)
                assert page.locator("#datos-table-container tbody tr").count() >= 1
                dl_href = page.locator("#datos-download-link").get_attribute("href") or ""
                assert dl_href.endswith(f"tables/{cslug}.csv")
                dl_resp = context.request.get(f"http://127.0.0.1:{port}{dl_href}")
                assert dl_resp.status == 200, f"Download failed for {dl_href}: {dl_resp.status}"

            # Open row detail modal on /datos/ and scan for jargon
            page.locator("#datos-table-container tbody tr").first.click()
            page.wait_for_timeout(300)
            assert page.locator('[data-testid="row-detail-dialog"][open]').count() == 1
            _assert_no_jargon(page.locator("#row-detail-dialog").inner_text(), "/datos/ row detail modal")
            page.keyboard.press("Escape")

            # 6b. Async out-of-order fetch race regression tests (via Playwright page.route latency injection)
            race_errors: list[str] = []

            # /series/ race: delay comercio_exterior.json by 500ms while switching comercio_exterior -> turismo_servicios
            race_series = context.new_page()
            race_series.on(
                "console",
                lambda msg: race_errors.append(f"series-race console: {msg.text}") if msg.type == "error" else None,
            )
            race_series.on("pageerror", lambda exc: race_errors.append(f"series-race pageerror: {exc}"))
            race_series.route(
                "**/data/series_samples/comercio_exterior.json",
                lambda route: route.continue_(url=f"{route.request.url}?delay_ms=500"),
            )
            race_series.goto(url_for("/series/?familia=precios_ipc"), wait_until="networkidle")
            race_series.wait_for_timeout(300)
            race_series.select_option("#series-family-select", "comercio_exterior")
            race_series.wait_for_timeout(50)
            race_series.select_option("#series-family-select", "turismo_servicios")
            race_series.wait_for_timeout(900)
            assert race_series.locator("#series-family-select").input_value() == "turismo_servicios"
            race_meta = race_series.locator("#series-meta").inner_text()
            assert "Turismo" in race_meta, f"Stale comercio_exterior response overwrote /series/ meta: {race_meta!r}"
            assert "familia=turismo_servicios" in race_series.url, f"Mismatched URL after /series/ race: {race_series.url}"
            assert "COMERCIO_EXTERIOR" not in race_series.url, f"Stale serie leaked into URL: {race_series.url}"
            race_series.close()

            # /datos/ race: delay atencion_usuario.json by 500ms while switching atencion_usuario -> cobertura_departamental
            race_datos = context.new_page()
            race_datos.on(
                "console",
                lambda msg: race_errors.append(f"datos-race console: {msg.text}") if msg.type == "error" else None,
            )
            race_datos.on("pageerror", lambda exc: race_errors.append(f"datos-race pageerror: {exc}"))
            race_datos.route(
                "**/data/previews/atencion_usuario.json",
                lambda route: route.continue_(url=f"{route.request.url}?delay_ms=500"),
            )
            race_datos.goto(url_for("/datos/?tabla=familias_resumen"), wait_until="networkidle")
            race_datos.wait_for_timeout(300)
            race_datos.select_option("#datos-table-select", "atencion_usuario")
            race_datos.wait_for_timeout(50)
            race_datos.select_option("#datos-table-select", "cobertura_departamental")
            race_datos.wait_for_timeout(900)
            assert race_datos.locator("#datos-table-select").input_value() == "cobertura_departamental"
            race_caption = race_datos.locator("#datos-table-container caption").inner_text()
            race_row_count = race_datos.locator("#datos-table-container tbody tr").count()
            assert "Cobertura por departamento" in race_caption, (
                f"Stale atencion_usuario response overwrote /datos/ table caption: {race_caption!r}"
            )
            assert race_row_count == 9, (
                f"Expected 9 rows for cobertura_departamental after /datos/ race, got {race_row_count}"
            )
            race_datos.close()
            assert not race_errors, f"Runtime errors during async race tests: {race_errors}"

            # 7. Mobile responsive check (390x844) across all 5 routes
            mobile = browser.new_context(viewport={"width": 390, "height": 844})
            mpage = mobile.new_page()
            for route in ROUTES:
                mpage.goto(url_for(route), wait_until="networkidle")
                mpage.wait_for_timeout(600)
                m_overflow = mpage.evaluate(
                    "document.documentElement.scrollWidth > window.innerWidth"
                )
                assert not m_overflow, f"Horizontal overflow on mobile (390px) for {route}"
            mobile.close()

            assert not external_requests, f"Unexpected external network calls: {external_requests}"
            assert not failed_responses, f"Failed HTTP requests: {failed_responses}"
            browser.close()
    finally:
        server.shutdown()

    print(
        f"ALL PLAYWRIGHT MINIMALIST EXPLORER CHECKS PASSED "
        f"(base_path={base_path!r}, 5 routes, desktop+mobile, 13 families x 0 normalized duplicates, "
        f"modals jargon-free, ?depto= deep-link, family-scoped obs, multi-year ranges intact, "
        f"async race guards verified, 0 OJS leaks, 0 errors)."
    )


def test_explorer_minimal_e2e() -> None:
    """Pytest entrypoint for the Playwright E2E suite."""
    run_suite()


if __name__ == "__main__":
    run_suite()
    sys.exit(0)
