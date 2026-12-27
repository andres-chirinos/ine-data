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
} from './runtime.js';

export async function mountOverview() {
  const summary = await fetchJson('summary.json');
  const base = getBaseUrl();

  // 1. Horizontal bar chart of observations by family
  const { main } = createOjsModule();
  defineResponsiveWidth(main, '#overview-families-chart', 280, 720);

  defineChart(
    main,
    'familiesChart',
    '#overview-families-chart',
    (Plot, width) =>
      Plot.plot({
        width,
        height: 410,
        marginLeft: Math.min(200, Math.max(130, Math.floor(width * 0.36))),
        marginRight: 52,
        marginTop: 8,
        marginBottom: 32,
        style: PLOT_STYLE,
        x: {
          label: 'Observaciones registradas',
          grid: true,
          tickFormat: (d) => (d >= 1000 ? `${Math.round(d / 1000)}k` : String(d)),
        },
        y: { label: null },
        marks: [
          Plot.barX(summary.familias, {
            x: 'observaciones',
            y: 'nombre',
            sort: { y: '-x' },
            fill: (d) =>
              d.categoria === 'economía'
                ? PALETTE.primary
                : d.categoria === 'social'
                  ? PALETTE.danger
                  : PALETTE.accent,
            rx: 2,
            tip: true,
          }),
          Plot.text(summary.familias, {
            x: 'observaciones',
            y: 'nombre',
            text: (d) => fmtInt(d.observaciones),
            dx: 6,
            textAnchor: 'start',
            fontSize: 11,
            fill: PALETTE.slate,
          }),
        ],
      }),
    ['Plot', 'width'],
  );

  // 2. Historical coverage timeline (1980-2026)
  const { main: mainTime } = createOjsModule();
  defineResponsiveWidth(mainTime, '#overview-timeline-chart', 280, 720);
  defineChart(
    mainTime,
    'timelineChart',
    '#overview-timeline-chart',
    (Plot, width) =>
      Plot.plot({
        width,
        height: 240,
        marginLeft: 48,
        marginRight: 16,
        marginTop: 12,
        marginBottom: 32,
        style: PLOT_STYLE,
        x: { label: 'Año', tickFormat: (d) => String(d) },
        y: { label: 'Series activas', grid: true },
        marks: [
          Plot.areaY(summary.timeline, {
            x: 'anio',
            y: 'series',
            fill: PALETTE.primary,
            fillOpacity: 0.14,
          }),
          Plot.lineY(summary.timeline, {
            x: 'anio',
            y: 'series',
            stroke: PALETTE.primary,
            strokeWidth: 2,
            tip: true,
          }),
        ],
      }),
    ['Plot', 'width'],
  );

  // 3. Access breakdown chart for the 121 national studies
  const { main: mainAcc } = createOjsModule();
  defineResponsiveWidth(mainAcc, '#overview-access-chart', 280, 720);
  defineChart(
    mainAcc,
    'accessChart',
    '#overview-access-chart',
    (Plot, width) =>
      Plot.plot({
        width,
        height: 195,
        marginLeft: Math.min(155, Math.max(115, Math.floor(width * 0.34))),
        marginRight: 40,
        marginTop: 8,
        marginBottom: 28,
        style: PLOT_STYLE,
        x: { label: 'Estudios', grid: true },
        y: { label: null },
        marks: [
          Plot.barX(summary.acceso, {
            x: 'estudios',
            y: 'etiqueta',
            sort: { y: '-x' },
            fill: (d) => (d.grupo === 'Libre' ? PALETTE.primary : PALETTE.accent),
            rx: 2,
            tip: true,
          }),
          Plot.text(summary.acceso, {
            x: 'estudios',
            y: 'etiqueta',
            text: (d) => String(d.estudios),
            dx: 6,
            textAnchor: 'start',
            fontSize: 11,
            fill: PALETTE.slate,
          }),
        ],
      }),
    ['Plot', 'width'],
  );

  // 4. Sortable editorial summary table of the 15 families
  renderSortableTable({
    container: '#overview-families-table',
    caption: 'Resumen de las 15 familias estadísticas oficiales de Bolivia',
    rows: summary.familias,
    columns: [
      {
        key: 'nombre',
        label: 'Familia',
        render: (row) => {
          const a = document.createElement('a');
          a.href = row.tiene_series_temporales
            ? `${base}series/?familia=${encodeURIComponent(row.slug)}`
            : `${base}datos/?tabla=${encodeURIComponent(row.slug)}`;
          a.textContent = row.nombre;
          return a;
        },
      },
      {
        key: 'categoria',
        label: 'Ámbito',
        render: (row) =>
          row.categoria.charAt(0).toUpperCase() + row.categoria.slice(1),
      },
      { key: 'series', label: 'Series', numeric: true },
      { key: 'observaciones', label: 'Observaciones', numeric: true },
      { key: 'archivos', label: 'Cuadros', numeric: true },
      {
        key: 'periodo',
        label: 'Período',
        value: (r) => r.inicio,
        render: (r) => `${r.inicio}–${r.fin}`,
      },
    ],
  });
}
