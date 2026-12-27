import boliviaGeoRaw from '../data/bolivia-deptos.json';
import {
  PALETTE,
  PLOT_STYLE,
  createOjsModule,
  defineChart,
  defineResponsiveWidth,
  fetchJson,
  fmtInt,
  renderSortableTable,
  rewindForD3Geo,
} from './runtime.js';

const boliviaGeo = rewindForD3Geo(boliviaGeoRaw);

export async function mountTerritorio() {
  const territorio = await fetchJson('territorio.json');
  const famSelect = document.getElementById('territorio-family-select');
  const statusEl = document.getElementById('territorio-status');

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

  const { main: mapMain } = createOjsModule();
  const { main: barMain } = createOjsModule();
  defineResponsiveWidth(mapMain, '#territorio-map-chart', 280, 620);
  defineResponsiveWidth(barMain, '#territorio-bar-chart', 280, 620);

  let renderSeq = 0;

  function render() {
    const selectedFam =
      famSelect instanceof HTMLSelectElement ? famSelect.value : '__all__';
    const famLabel =
      selectedFam === '__all__'
        ? 'Todas las familias'
        : territorio.familias.find((f) => f.slug === selectedFam)?.nombre || selectedFam;

    const rows = territorio.departamentos.map((d) => ({
      codigo: d.codigo,
      departamento: d.departamento,
      sigla: d.sigla,
      series: selectedFam === '__all__' ? d.series : Number(d.por_familia[selectedFam] || 0),
      observaciones: d.observaciones,
      familias_activas: d.familias_activas,
    }));

    const byCode = new Map(rows.map((r) => [r.codigo, r]));
    const totalSeries = rows.reduce((acc, r) => acc + r.series, 0);
    const activeDeptos = rows.filter((r) => r.series > 0).length;

    if (statusEl) {
      statusEl.textContent =
        `${famLabel}: ${fmtInt(totalSeries)} series territoriales en ${activeDeptos} de 9 departamentos`;
    }

    const features = boliviaGeo.features.map((feat) => {
      const code = String(feat.properties.codigo_ine || '').padStart(2, '0');
      const rec = byCode.get(code) || { series: 0, observaciones: 0, departamento: feat.properties.departamento };
      return {
        ...feat,
        properties: {
          ...feat.properties,
          series: rec.series,
          observaciones: rec.observaciones,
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
    }));

    const maxSeries = Math.max(1, ...rows.map((r) => r.series));

    renderSeq += 1;
    defineChart(
      mapMain,
      `boliviaMap_${renderSeq}`,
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
              stroke: '#FFFFFF',
              strokeWidth: 1.4,
              tip: true,
              title: (d) =>
                `${d.properties.departamento}\n${fmtInt(d.properties.series)} series`,
            }),
            Plot.text(centroids, {
              x: 'lon',
              y: 'lat',
              text: (d) => `${d.sigla}\n${fmtInt(d.series)}`,
              fontSize: 10,
              fontWeight: 600,
              fill: (d) => (d.series > maxSeries * 0.55 ? '#FFFFFF' : PALETTE.dark),
              textAnchor: 'middle',
            }),
          ],
        }),
      ['Plot', 'width'],
    );

    defineChart(
      barMain,
      `deptoBars_${renderSeq}`,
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
              fill: PALETTE.primary,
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
      columns: [
        { key: 'departamento', label: 'Departamento' },
        { key: 'sigla', label: 'Sigla' },
        { key: 'series', label: 'Series', numeric: true },
        { key: 'observaciones', label: 'Observaciones totales', numeric: true },
        { key: 'familias_activas', label: 'Familias activas', numeric: true },
      ],
    });
  }

  if (famSelect) {
    famSelect.addEventListener('change', render);
  }
  render();
}
