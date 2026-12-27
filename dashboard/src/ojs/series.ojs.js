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
  const searchInput = document.getElementById('series-search-input');
  const seriesSelect = document.getElementById('series-item-select');
  const statusEl = document.getElementById('series-status');
  const metaEl = document.getElementById('series-meta');
  const chartContainer = document.getElementById('series-line-chart');
  const tableContainer = document.getElementById('series-points-table');

  if (
    !(famSelect instanceof HTMLSelectElement) ||
    !(searchInput instanceof HTMLInputElement) ||
    !(seriesSelect instanceof HTMLSelectElement)
  ) {
    return;
  }

  // Populate family selector
  famSelect.innerHTML = '';
  for (const fam of summary.familias) {
    const opt = document.createElement('option');
    opt.value = fam.slug;
    opt.textContent = `${fam.nombre} (${fmtInt(fam.series)} series)`;
    famSelect.appendChild(opt);
  }

  const params = new URLSearchParams(window.location.search);
  const initialFam = params.get('familia');
  if (initialFam && summary.familias.some((f) => f.slug === initialFam)) {
    famSelect.value = initialFam;
  } else if (summary.familias.length) {
    famSelect.value = summary.familias[0].slug;
  }

  const sampleCache = new Map();
  let currentPoints = [];
  let currentMeta = null;

  async function loadFamilySample(slug) {
    if (sampleCache.has(slug)) return sampleCache.get(slug);
    const data = await fetchJson(`series_samples/${slug}.json`);
    sampleCache.set(slug, data);
    return data;
  }

  const { main } = createOjsModule();
  defineResponsiveWidth(main, '#series-line-chart', 280, 1100);
  let redrawTrigger = 0;

  function renderChartAndTable() {
    if (!currentMeta || !currentPoints.length) {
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

    if (metaEl) {
      metaEl.textContent =
        `${currentMeta.familia} · Unidad: ${currentMeta.unidad} · ` +
        `${fmtInt(currentPoints.length)} observaciones · ` +
        `Último valor (${lastPt.periodo || lastPt.fecha}): ${fmtDec(lastPt.valor)} · ` +
        `Rango: ${fmtDec(minVal)} a ${fmtDec(maxVal)}`;
    }

    redrawTrigger += 1;
    const chartName = `seriesPlot_${redrawTrigger}`;

    defineChart(
      main,
      chartName,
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

  async function refreshSeriesList() {
    const slug = famSelect.value;
    const q = norm(searchInput.value).trim();
    const list = catalog.filter(
      (item) =>
        item.familia_slug === slug &&
        (!q || norm(`${item.nombre} ${item.departamento} ${item.unidad}`).includes(q)),
    );

    seriesSelect.innerHTML = '';
    for (const item of list) {
      const opt = document.createElement('option');
      opt.value = item.id;
      const shortLabel =
        item.nombre.length > 96 ? `${item.nombre.slice(0, 95)}…` : item.nombre;
      opt.textContent = `${shortLabel} (${item.observaciones})`;
      seriesSelect.appendChild(opt);
    }

    if (statusEl) {
      statusEl.textContent = `${list.length} series destacadas disponibles en esta selección`;
    }

    if (!list.length) {
      currentMeta = null;
      currentPoints = [];
      renderChartAndTable();
      return;
    }

    const sample = await loadFamilySample(slug);
    const activeId = seriesSelect.value || list[0].id;
    currentMeta = list.find((item) => item.id === activeId) || list[0];
    currentPoints = sample.series[currentMeta.id] || [];
    renderChartAndTable();
  }

  async function onSeriesChange() {
    const slug = famSelect.value;
    const sample = await loadFamilySample(slug);
    const activeId = seriesSelect.value;
    currentMeta = catalog.find((item) => item.id === activeId) || null;
    currentPoints = currentMeta ? sample.series[currentMeta.id] || [] : [];
    renderChartAndTable();
  }

  famSelect.addEventListener('change', refreshSeriesList);
  searchInput.addEventListener('input', refreshSeriesList);
  seriesSelect.addEventListener('change', onSeriesChange);

  await refreshSeriesList();
}
