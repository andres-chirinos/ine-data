import {
  PALETTE,
  PLOT_STYLE,
  createOjsModule,
  defineChart,
  defineResponsiveWidth,
  fetchJson,
  fmtDec,
  fmtInt,
  renderSortableTable,
} from './runtime.js';

function norm(s) {
  return String(s ?? '')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase();
}

export async function mountSeriesExplorer() {
  const [summary, catalog] = await Promise.all([
    fetchJson('summary.json'),
    fetchJson('series_catalog.json'),
  ]);

  const famSelect = document.getElementById('series-family-select');
  const deptoSelect = document.getElementById('series-depto-select');
  const searchInput = document.getElementById('series-search-input');
  const seriesSelect = document.getElementById('series-item-select');
  const statusEl = document.getElementById('series-status');
  const fullTitleEl = document.getElementById('series-full-title');
  const metaEl = document.getElementById('series-meta');
  const chartContainer = document.getElementById('series-line-chart');
  const tableContainer = document.getElementById('series-points-table');

  if (
    !(famSelect instanceof HTMLSelectElement) ||
    !(deptoSelect instanceof HTMLSelectElement) ||
    !(searchInput instanceof HTMLInputElement) ||
    !(seriesSelect instanceof HTMLSelectElement)
  ) {
    return;
  }

  // Only temporal families (observaciones >= 2) are shown in /series/;
  // 1-observation cross-sectional families live in /datos/.
  const temporalFamilies = summary.familias.filter((f) => f.tiene_series_temporales);

  famSelect.innerHTML = '';
  for (const fam of temporalFamilies) {
    const opt = document.createElement('option');
    opt.value = fam.slug;
    opt.textContent = `${fam.nombre} (${fmtInt(fam.series_temporales ?? fam.series)} series)`;
    famSelect.appendChild(opt);
  }

  const params = new URLSearchParams(window.location.search);
  const initialFam = params.get('familia');
  const initialDeptoParam = params.get('depto') || '';
  const initialSerieParam = params.get('serie') || '';

  if (initialFam && temporalFamilies.some((f) => f.slug === initialFam)) {
    famSelect.value = initialFam;
  } else if (temporalFamilies.length) {
    famSelect.value = temporalFamilies[0].slug;
  }

  const sampleCache = new Map();
  let currentPoints = [];
  let currentMeta = null;
  let pendingDepto = initialDeptoParam;
  let pendingSerie = initialSerieParam;
  let loadSeq = 0;

  async function loadFamilySample(slug) {
    if (sampleCache.has(slug)) return sampleCache.get(slug);
    const data = await fetchJson(`series_samples/${slug}.json`);
    sampleCache.set(slug, data);
    return data;
  }

  const { runtime, main } = createOjsModule();
  defineResponsiveWidth(main, '#series-line-chart', 280, 1100);
  // Expose runtime variable count for automated leak verification
  if (typeof window !== 'undefined') {
    window.__INE_SERIES_RUNTIME__ = runtime;
  }

  function syncUrl() {
    if (typeof window === 'undefined' || !window.history?.replaceState) return;
    const url = new URL(window.location.href);
    url.searchParams.set('familia', famSelect.value);
    if (deptoSelect.value && deptoSelect.value !== '__all__') {
      url.searchParams.set('depto', deptoSelect.value);
    } else {
      url.searchParams.delete('depto');
    }
    if (currentMeta?.id) {
      url.searchParams.set('serie', currentMeta.id);
    } else {
      url.searchParams.delete('serie');
    }
    window.history.replaceState(null, '', url.toString());
  }

  function populateDeptoOptions(slug, preferredDepto = '') {
    const famItems = catalog.filter((item) => item.familia_slug === slug);
    const deptoMap = new Map();
    let hasNacional = false;
    let hasMulti = false;
    let hasIntl = false;

    for (const item of famItems) {
      if (item.departamento_codigo) {
        deptoMap.set(item.departamento_codigo, item.departamento);
      } else if (item.ambito === 'Nacional' || item.departamento === 'Nacional') {
        hasNacional = true;
      } else if (item.ambito === 'Multidepartamental' || item.departamento === 'Multidepartamental') {
        hasMulti = true;
      } else if (item.ambito === 'Internacional' || item.departamento === 'Internacional') {
        hasIntl = true;
      }
    }

    const prevValue = preferredDepto || deptoSelect.value || '__all__';
    deptoSelect.innerHTML = '';

    const allOpt = document.createElement('option');
    allOpt.value = '__all__';
    allOpt.textContent = 'Todos los ámbitos';
    deptoSelect.appendChild(allOpt);

    if (hasNacional) {
      const opt = document.createElement('option');
      opt.value = 'Nacional';
      opt.textContent = 'Nacional';
      deptoSelect.appendChild(opt);
    }

    const sortedCodes = [...deptoMap.keys()].sort();
    for (const code of sortedCodes) {
      const opt = document.createElement('option');
      opt.value = code;
      opt.textContent = deptoMap.get(code);
      deptoSelect.appendChild(opt);
    }

    if (hasMulti) {
      const opt = document.createElement('option');
      opt.value = 'Multidepartamental';
      opt.textContent = 'Multidepartamental';
      deptoSelect.appendChild(opt);
    }
    if (hasIntl) {
      const opt = document.createElement('option');
      opt.value = 'Internacional';
      opt.textContent = 'Internacional';
      deptoSelect.appendChild(opt);
    }

    // Match preferredDepto by exact value, padded 2-digit code, or normalized department name
    const pNorm = norm(prevValue).trim();
    const padded = /^\d{1,2}$/.test(pNorm) ? pNorm.padStart(2, '0') : pNorm;
    let matchedValue = '__all__';
    for (const opt of deptoSelect.options) {
      if (
        opt.value === prevValue ||
        opt.value === padded ||
        norm(opt.textContent) === pNorm
      ) {
        matchedValue = opt.value;
        break;
      }
    }
    deptoSelect.value = matchedValue;
  }

  function renderChartAndTable() {
    if (!currentMeta || !currentPoints.length) {
      if (fullTitleEl) fullTitleEl.textContent = '';
      if (metaEl) metaEl.textContent = '';
      if (chartContainer) {
        chartContainer.innerHTML =
          '<p class="ojs-status">Seleccione una serie con observaciones disponibles.</p>';
      }
      if (tableContainer) tableContainer.innerHTML = '';
      return;
    }

    const datedPts = currentPoints
      .filter((p) => p.fecha && /^\d{4}-\d{2}-\d{2}$/.test(p.fecha))
      .map((p) => ({ ...p, dt: new Date(`${p.fecha}T00:00:00Z`) }));

    const vals = currentPoints.map((p) => p.valor).filter(Number.isFinite);
    const minVal = vals.length ? Math.min(...vals) : null;
    const maxVal = vals.length ? Math.max(...vals) : null;
    const lastPt = currentPoints[currentPoints.length - 1];

    if (fullTitleEl) {
      fullTitleEl.textContent = currentMeta.nombre;
    }
    if (metaEl) {
      const scopeLabel = currentMeta.departamento || currentMeta.ambito || 'Nacional';
      metaEl.textContent =
        `${currentMeta.familia} · Territorio: ${scopeLabel} · Unidad: ${currentMeta.unidad} · ` +
        `${fmtInt(currentPoints.length)} observaciones · ` +
        `Último valor (${lastPt.periodo || lastPt.fecha}): ${fmtDec(lastPt.valor)} · ` +
        `Rango: ${fmtDec(minVal)} a ${fmtDec(maxVal)}`;
    }

    // Fixed variable name 'seriesPlot' — defineChart disposes previous variable cleanly (0 leaks)
    defineChart(
      main,
      'seriesPlot',
      '#series-line-chart',
      (Plot, width) => {
        if (datedPts.length >= 2) {
          return Plot.plot({
            width,
            height: 330,
            marginLeft: 64,
            marginRight: 20,
            marginTop: 14,
            marginBottom: 36,
            style: PLOT_STYLE,
            x: { label: 'Período', type: 'utc' },
            y: { label: currentMeta.unidad, grid: true },
            marks: [
              Plot.areaY(datedPts, {
                x: 'dt',
                y: 'valor',
                fill: PALETTE.primary,
                fillOpacity: 0.1,
              }),
              Plot.lineY(datedPts, {
                x: 'dt',
                y: 'valor',
                stroke: PALETTE.primary,
                strokeWidth: 2,
              }),
              Plot.dot(datedPts, {
                x: 'dt',
                y: 'valor',
                r: datedPts.length > 80 ? 2 : 3.2,
                fill: PALETTE.primary,
                tip: true,
                title: (d) =>
                  `${d.periodo || d.fecha}\n${fmtDec(d.valor)} (${currentMeta.unidad})`,
              }),
            ],
          });
        }
        const slice = currentPoints.slice(0, 30);
        return Plot.plot({
          width,
          height: Math.max(240, slice.length * 24 + 50),
          marginLeft: 180,
          marginRight: 40,
          marginTop: 10,
          marginBottom: 32,
          style: PLOT_STYLE,
          x: { label: currentMeta.unidad, grid: true },
          y: { label: null },
          marks: [
            Plot.barX(slice, {
              x: 'valor',
              y: 'periodo',
              fill: PALETTE.primary,
              rx: 2,
              tip: true,
            }),
          ],
        });
      },
      ['Plot', 'width'],
    );

    renderSortableTable({
      container: '#series-points-table',
      caption: `Observaciones de ${currentMeta.nombre}`,
      rows: [...currentPoints].reverse().slice(0, 120),
      columns: [
        { key: 'fecha', label: 'Fecha' },
        { key: 'periodo', label: 'Período' },
        {
          key: 'valor',
          label: 'Valor',
          numeric: true,
          render: (r) => fmtDec(r.valor),
        },
      ],
    });
  }

  async function refreshSeriesList({ rebuildDeptos = false } = {}) {
    const seq = ++loadSeq;
    const slug = famSelect.value;
    if (rebuildDeptos) {
      populateDeptoOptions(slug, pendingDepto);
      pendingDepto = '';
    }

    const deptoFilter = deptoSelect.value;
    const q = norm(searchInput.value).trim();

    const list = catalog.filter((item) => {
      if (item.familia_slug !== slug) return false;
      if (deptoFilter && deptoFilter !== '__all__') {
        const matchesCode = item.departamento_codigo && item.departamento_codigo === deptoFilter;
        const matchesScope = item.departamento === deptoFilter || item.ambito === deptoFilter;
        if (!matchesCode && !matchesScope) return false;
      }
      if (q) {
        const hay = norm(`${item.etiqueta} ${item.nombre} ${item.departamento} ${item.unidad}`);
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    seriesSelect.innerHTML = '';
    for (const item of list) {
      const opt = document.createElement('option');
      opt.value = item.id;
      opt.textContent = `${item.etiqueta} (${fmtInt(item.observaciones)})`;
      seriesSelect.appendChild(opt);
    }

    if (pendingSerie && list.some((item) => item.id === pendingSerie)) {
      seriesSelect.value = pendingSerie;
    }
    pendingSerie = '';

    if (statusEl) {
      const scopeNote =
        deptoFilter && deptoFilter !== '__all__'
          ? ` en ${deptoSelect.options[deptoSelect.selectedIndex]?.textContent || deptoFilter}`
          : '';
      statusEl.textContent = `${fmtInt(list.length)} series destacadas disponibles${scopeNote}`;
    }

    if (!list.length) {
      currentMeta = null;
      currentPoints = [];
      renderChartAndTable();
      syncUrl();
      return;
    }

    const sample = await loadFamilySample(slug);
    if (seq !== loadSeq) return;
    const activeId = seriesSelect.value || list[0].id;
    currentMeta = list.find((item) => item.id === activeId) || list[0];
    currentPoints = sample.series[currentMeta.id] || [];
    renderChartAndTable();
    syncUrl();
  }

  async function onSeriesChange() {
    const seq = ++loadSeq;
    const slug = famSelect.value;
    const sample = await loadFamilySample(slug);
    if (seq !== loadSeq) return;
    const activeId = seriesSelect.value;
    currentMeta = catalog.find((item) => item.id === activeId) || null;
    currentPoints = currentMeta ? sample.series[currentMeta.id] || [] : [];
    renderChartAndTable();
    syncUrl();
  }

  famSelect.addEventListener('change', () => refreshSeriesList({ rebuildDeptos: true }));
  deptoSelect.addEventListener('change', () => refreshSeriesList({ rebuildDeptos: false }));
  searchInput.addEventListener('input', () => refreshSeriesList({ rebuildDeptos: false }));
  seriesSelect.addEventListener('change', onSeriesChange);

  await refreshSeriesList({ rebuildDeptos: true });
}
