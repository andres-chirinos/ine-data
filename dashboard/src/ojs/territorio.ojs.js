import boliviaGeoRaw from '../data/bolivia-deptos.json';
import {
  PALETTE,
  PLOT_STYLE,
  createOjsModule,
  defineChart,
  defineResponsiveWidth,
  fetchJson,
  fmtInt,
  getBaseUrl,
  renderSortableTable,
  rewindForD3Geo,
} from './runtime.js';

const boliviaGeo = rewindForD3Geo(boliviaGeoRaw);

function norm(s) {
  return String(s ?? '')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase();
}

export async function mountTerritorio() {
  const territorio = await fetchJson('territorio.json');
  const base = getBaseUrl();

  const famSelect = document.getElementById('territorio-family-select');
  const deptoSelect = document.getElementById('territorio-depto-select');
  const statusEl = document.getElementById('territorio-status');
  const detailPanel = document.getElementById('territorio-detail-panel');
  const detailBody = document.getElementById('territorio-detail-body');
  const clearDeptoBtn = document.getElementById('territorio-clear-depto');
  const multiBody = document.getElementById('territorio-multi-body');

  const famNameBySlug = new Map(territorio.familias.map((f) => [f.slug, f.nombre]));

  if (famSelect instanceof HTMLSelectElement) {
    famSelect.innerHTML = '';
    const allOpt = document.createElement('option');
    allOpt.value = '__all__';
    allOpt.textContent = 'Todas las familias temáticas';
    famSelect.appendChild(allOpt);
    for (const fam of territorio.familias) {
      const opt = document.createElement('option');
      opt.value = fam.slug;
      opt.textContent = `${fam.nombre} (${fmtInt(fam.series)} series)`;
      famSelect.appendChild(opt);
    }
  }

  if (deptoSelect instanceof HTMLSelectElement) {
    deptoSelect.innerHTML = '';
    const allOpt = document.createElement('option');
    allOpt.value = '__all__';
    allOpt.textContent = 'Todo Bolivia (9 departamentos)';
    deptoSelect.appendChild(allOpt);
    for (const d of territorio.departamentos) {
      const opt = document.createElement('option');
      opt.value = d.codigo;
      opt.textContent = `${d.departamento} (${d.sigla})`;
      deptoSelect.appendChild(opt);
    }
  }

  // Resolve ?familia= and ?depto= deep-links (supports 2-digit code "03" or name "Cochabamba")
  const params = new URLSearchParams(window.location.search);
  const initFam = params.get('familia');
  if (
    initFam &&
    famSelect instanceof HTMLSelectElement &&
    territorio.familias.some((f) => f.slug === initFam)
  ) {
    famSelect.value = initFam;
  }

  function resolveDeptoCode(raw) {
    if (!raw) return '__all__';
    const clean = norm(raw).trim();
    const padded = /^\d{1,2}$/.test(clean) ? clean.padStart(2, '0') : clean;
    const match = territorio.departamentos.find(
      (d) =>
        d.codigo === padded ||
        norm(d.departamento) === clean ||
        norm(d.sigla) === clean,
    );
    return match ? match.codigo : '__all__';
  }

  let selectedDepto = resolveDeptoCode(params.get('depto'));
  if (deptoSelect instanceof HTMLSelectElement) {
    deptoSelect.value = selectedDepto;
  }

  const { runtime: mapRuntime, main: mapMain } = createOjsModule();
  const { runtime: barRuntime, main: barMain } = createOjsModule();
  defineResponsiveWidth(mapMain, '#territorio-map-chart', 280, 620);
  defineResponsiveWidth(barMain, '#territorio-bar-chart', 280, 620);

  if (typeof window !== 'undefined') {
    window.__INE_TERRITORIO_RUNTIMES__ = { mapRuntime, barRuntime };
  }

  function syncUrl() {
    if (typeof window === 'undefined' || !window.history?.replaceState) return;
    const url = new URL(window.location.href);
    const fam = famSelect instanceof HTMLSelectElement ? famSelect.value : '__all__';
    if (fam && fam !== '__all__') {
      url.searchParams.set('familia', fam);
    } else {
      url.searchParams.delete('familia');
    }
    if (selectedDepto && selectedDepto !== '__all__') {
      url.searchParams.set('depto', selectedDepto);
    } else {
      url.searchParams.delete('depto');
    }
    window.history.replaceState(null, '', url.toString());
  }

  function renderDetailPanel(selectedFam) {
    if (!detailPanel || !detailBody) return;
    if (!selectedDepto || selectedDepto === '__all__') {
      detailPanel.hidden = true;
      detailBody.innerHTML = '';
      return;
    }

    const dep = territorio.departamentos.find((d) => d.codigo === selectedDepto);
    if (!dep) {
      detailPanel.hidden = true;
      return;
    }

    detailPanel.hidden = false;
    detailBody.innerHTML = '';

    const scopedSeries =
      selectedFam === '__all__' ? dep.series : Number(dep.por_familia[selectedFam] || 0);
    const scopedObs =
      selectedFam === '__all__'
        ? dep.observaciones
        : Number((dep.por_familia_obs || {})[selectedFam] || 0);
    const scopedFams = selectedFam === '__all__' ? dep.familias_activas : scopedSeries > 0 ? 1 : 0;

    const head = document.createElement('p');
    head.className = 'series-full-title';
    head.textContent = `${dep.departamento} (${dep.sigla}) — ${fmtInt(scopedSeries)} series · ${fmtInt(scopedObs)} observaciones · ${scopedFams} ${scopedFams === 1 ? 'familia activa' : 'familias activas'}`;
    detailBody.appendChild(head);

    const famEntries = Object.entries(dep.por_familia)
      .filter(([, count]) => count > 0)
      .sort((a, b) => b[1] - a[1]);

    if (famEntries.length) {
      const sub = document.createElement('p');
      sub.className = 'panel-desc';
      sub.textContent = `Familias temáticas disponibles en ${dep.departamento} (seleccione una para abrir sus series históricas):`;
      detailBody.appendChild(sub);

      const list = document.createElement('div');
      list.className = 'depto-fam-links';
      for (const [slug, cnt] of famEntries) {
        const obs = Number((dep.por_familia_obs || {})[slug] || 0);
        const a = document.createElement('a');
        a.className = `btn-action${selectedFam === slug ? ' primary' : ''}`;
        a.href = `${base}series/?familia=${encodeURIComponent(slug)}&depto=${encodeURIComponent(dep.codigo)}`;
        a.textContent = `${famNameBySlug.get(slug) || slug}: ${fmtInt(cnt)} series (${fmtInt(obs)} obs.)`;
        list.appendChild(a);
      }
      detailBody.appendChild(list);
    }
  }

  function renderMultiPanel(selectedFam) {
    if (!multiBody) return;
    const multi = territorio.multidepartamental;
    if (!multi) return;
    multiBody.innerHTML = '';

    const mSeries =
      selectedFam === '__all__' ? multi.series : Number((multi.por_familia || {})[selectedFam] || 0);
    const mObs =
      selectedFam === '__all__'
        ? multi.observaciones
        : Number((multi.por_familia_obs || {})[selectedFam] || 0);
    const mFams =
      selectedFam === '__all__' ? multi.familias_activas : mSeries > 0 ? 1 : 0;

    const summaryLine = document.createElement('p');
    summaryLine.className = 'multi-summary-strip';
    summaryLine.innerHTML =
      `<strong>${fmtInt(mSeries)}</strong> series multidepartamentales · ` +
      `<strong>${fmtInt(mObs)}</strong> observaciones · ` +
      `<strong>${fmtInt(mFams)}</strong> ${mFams === 1 ? 'familia' : 'familias'}`;

    const note = document.createElement('p');
    note.className = 'panel-desc';
    note.style.marginBottom = '0';
    note.textContent = multi.nota;

    multiBody.append(summaryLine, note);
  }

  function render() {
    const selectedFam =
      famSelect instanceof HTMLSelectElement ? famSelect.value : '__all__';
    const famLabel =
      selectedFam === '__all__'
        ? 'Todas las familias'
        : famNameBySlug.get(selectedFam) || selectedFam;

    const rows = territorio.departamentos.map((d) => {
      const seriesCount =
        selectedFam === '__all__' ? d.series : Number(d.por_familia[selectedFam] || 0);
      const obsCount =
        selectedFam === '__all__'
          ? d.observaciones
          : Number((d.por_familia_obs || {})[selectedFam] || 0);
      const famsActive =
        selectedFam === '__all__' ? d.familias_activas : seriesCount > 0 ? 1 : 0;
      return {
        codigo: d.codigo,
        departamento: d.departamento,
        sigla: d.sigla,
        series: seriesCount,
        observaciones: obsCount,
        familias_activas: famsActive,
      };
    });

    const byCode = new Map(rows.map((r) => [r.codigo, r]));
    const totalSeries = rows.reduce((acc, r) => acc + r.series, 0);
    const totalObs = rows.reduce((acc, r) => acc + r.observaciones, 0);
    const activeDeptos = rows.filter((r) => r.series > 0).length;

    if (statusEl) {
      const deptoObj =
        selectedDepto && selectedDepto !== '__all__' ? byCode.get(selectedDepto) : null;
      statusEl.textContent = deptoObj
        ? `${famLabel} · ${deptoObj.departamento}: ${fmtInt(deptoObj.series)} series y ${fmtInt(deptoObj.observaciones)} observaciones`
        : `${famLabel}: ${fmtInt(totalSeries)} series (${fmtInt(totalObs)} observaciones) en ${activeDeptos} de 9 departamentos`;
    }

    renderDetailPanel(selectedFam);
    renderMultiPanel(selectedFam);

    const features = boliviaGeo.features.map((feat) => {
      const code = String(feat.properties.codigo_ine || '').padStart(2, '0');
      const rec = byCode.get(code) || {
        series: 0,
        observaciones: 0,
        departamento: feat.properties.departamento,
      };
      return {
        ...feat,
        properties: {
          ...feat.properties,
          codigo_norm: code,
          series: rec.series,
          observaciones: rec.observaciones,
          selected: selectedDepto === code,
        },
      };
    });

    const fc = { type: 'FeatureCollection', features };
    const centroids = features.map((f) => ({
      lon: f.properties.centroid[0],
      lat: f.properties.centroid[1],
      sigla: f.properties.sigla,
      departamento: f.properties.departamento,
      series: f.properties.series,
      selected: f.properties.selected,
    }));

    const maxSeries = Math.max(1, ...rows.map((r) => r.series));

    // Fixed variable names ('boliviaMap', 'deptoBars') -> zero Observable leaks on filter change
    defineChart(
      mapMain,
      'boliviaMap',
      '#territorio-map-chart',
      (Plot, width) =>
        Plot.plot({
          width,
          height: 430,
          projection: { type: 'mercator', domain: fc, inset: 14 },
          style: PLOT_STYLE,
          color: {
            type: 'linear',
            domain: [0, maxSeries],
            range: ['#EDF3F7', PALETTE.primary],
            legend: true,
            label: 'Series por departamento',
          },
          marks: [
            Plot.geo(fc, {
              fill: (d) => d.properties.series,
              stroke: (d) => (d.properties.selected ? PALETTE.danger : '#FFFFFF'),
              strokeWidth: (d) => (d.properties.selected ? 2.6 : 1.4),
              tip: true,
              title: (d) =>
                `${d.properties.departamento}\n${fmtInt(d.properties.series)} series · ${fmtInt(d.properties.observaciones)} observaciones`,
            }),
            Plot.text(centroids, {
              x: 'lon',
              y: 'lat',
              text: (d) => `${d.sigla}\n${fmtInt(d.series)}`,
              fontSize: 10,
              fontWeight: (d) => (d.selected ? 700 : 600),
              fill: (d) => (d.series > maxSeries * 0.55 ? '#FFFFFF' : PALETTE.dark),
              textAnchor: 'middle',
            }),
          ],
        }),
      ['Plot', 'width'],
    );

    defineChart(
      barMain,
      'deptoBars',
      '#territorio-bar-chart',
      (Plot, width) =>
        Plot.plot({
          width,
          height: 360,
          marginLeft: 104,
          marginRight: 44,
          marginTop: 10,
          marginBottom: 32,
          style: PLOT_STYLE,
          x: { label: 'Series estadísticas', grid: true },
          y: { label: null },
          marks: [
            Plot.barX(rows, {
              x: 'series',
              y: 'departamento',
              sort: { y: '-x' },
              fill: (d) => (selectedDepto === d.codigo ? PALETTE.danger : PALETTE.primary),
              rx: 2,
              tip: true,
            }),
            Plot.text(rows, {
              x: 'series',
              y: 'departamento',
              text: (d) => fmtInt(d.series),
              dx: 6,
              textAnchor: 'start',
              fontSize: 11,
              fill: PALETTE.slate,
            }),
          ],
        }),
      ['Plot', 'width'],
    );

    renderSortableTable({
      container: '#territorio-table',
      caption: 'Cobertura estadística por departamento de Bolivia',
      rows: [...rows].sort((a, b) => b.series - a.series),
      isRowSelected: (r) => r.codigo === selectedDepto,
      onRowClick: (row) => {
        selectedDepto = selectedDepto === row.codigo ? '__all__' : row.codigo;
        if (deptoSelect instanceof HTMLSelectElement) {
          deptoSelect.value = selectedDepto;
        }
        render();
        syncUrl();
      },
      columns: [
        { key: 'departamento', label: 'Departamento' },
        { key: 'sigla', label: 'Sigla' },
        { key: 'series', label: 'Series', numeric: true },
        {
          key: 'observaciones',
          label: selectedFam === '__all__' ? 'Observaciones totales' : 'Observaciones',
          numeric: true,
        },
        { key: 'familias_activas', label: 'Familias activas', numeric: true },
      ],
    });
  }

  famSelect?.addEventListener('change', () => {
    render();
    syncUrl();
  });

  deptoSelect?.addEventListener('change', () => {
    selectedDepto = deptoSelect.value || '__all__';
    render();
    syncUrl();
  });

  clearDeptoBtn?.addEventListener('click', () => {
    selectedDepto = '__all__';
    if (deptoSelect instanceof HTMLSelectElement) {
      deptoSelect.value = '__all__';
    }
    render();
    syncUrl();
  });

  render();
}
