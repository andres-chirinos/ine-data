import {
  PALETTE,
  PLOT_STYLE,
  attachDialogLightDismiss,
  createOjsModule,
  defineChart,
  defineResponsiveWidth,
  dataUrl,
  fetchCsvRaw,
  fetchJson,
  fmtDec,
  fmtInt,
  renderSortableTable,
  safeHref,
} from './runtime.js';

function norm(s) {
  return String(s ?? '')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase();
}

const YEAR_COL_RE = /^(a[ñn]o|anio|inicio|fin|year|anio_inicio|anio_fin|a[ñn]o_inicio|a[ñn]o_fin)$/i;

export async function mountDatos() {
  const datasets = await fetchJson('datasets_index.json');

  const categoryButtons = [...document.querySelectorAll('#datos-category-tabs button[data-category]')];
  const tableSelect = document.getElementById('datos-table-select');
  const searchInput = document.getElementById('datos-search-input');
  const downloadLink = document.getElementById('datos-download-link');
  const descEl = document.getElementById('datos-table-desc');
  const statusEl = document.getElementById('datos-status');
  const dialog = document.getElementById('row-detail-dialog');
  const dialogBody = document.getElementById('row-detail-body');

  if (dialog instanceof HTMLDialogElement) {
    attachDialogLightDismiss(dialog);
    const closeBtn = dialog.querySelector('[data-dialog-close]');
    if (closeBtn) closeBtn.addEventListener('click', () => dialog.close());
    dialog.addEventListener('close', () => {
      dialog.returnValue = '';
    });
  }

  // Bar chart of rows per thematic table
  const { main } = createOjsModule();
  defineResponsiveWidth(main, '#datos-volume-chart', 280, 1080);
  defineChart(
    main,
    'datosVolumeChart',
    '#datos-volume-chart',
    (Plot, width) =>
      Plot.plot({
        width,
        height: Math.max(210, datasets.length * 28 + 44),
        marginLeft: Math.min(240, Math.max(140, Math.floor(width * 0.36))),
        marginRight: 54,
        marginTop: 8,
        marginBottom: 28,
        style: PLOT_STYLE,
        x: { label: 'Registros publicados', grid: true },
        y: { label: null },
        marks: [
          Plot.barX(datasets, {
            x: 'filas',
            y: 'titulo',
            sort: { y: '-x' },
            fill: PALETTE.primary,
            rx: 2,
            tip: true,
          }),
          Plot.text(datasets, {
            x: 'filas',
            y: 'titulo',
            text: (d) => fmtInt(d.filas),
            dx: 6,
            textAnchor: 'start',
            fontSize: 11,
            fill: PALETTE.slate,
          }),
        ],
      }),
    ['Plot', 'width'],
  );

  const tableCache = new Map();
  let activeCategory = 'todas';
  let renderSeq = 0;

  function resolveColumnType(ds, colName, sampleRows) {
    const declared = ds.column_types?.[colName];
    if (declared) return declared;
    if (
      (Array.isArray(ds.year_columns) && ds.year_columns.includes(colName)) ||
      YEAR_COL_RE.test(colName.trim())
    ) {
      return 'year';
    }
    const sample = sampleRows
      .slice(0, 20)
      .map((r) => r[colName])
      .filter((v) => v !== '' && v !== null && v !== undefined);
    if (!sample.length) return 'text';
    if (sample.every((v) => /^-?\d+$/.test(String(v).trim()))) return 'integer';
    if (sample.every((v) => /^-?\d+(\.\d+)?$/.test(String(v).trim()))) return 'decimal';
    return 'text';
  }

  function formatCellValue(val, colType) {
    if (val === null || val === undefined || val === '') return '—';
    if (colType === 'year') {
      const s = String(val).trim();
      const m = s.match(/^(\d{4})(?:\.0+)?$/);
      return m ? m[1] : s;
    }
    if (colType === 'integer') return fmtInt(val);
    if (colType === 'decimal') return fmtDec(val);
    return String(val);
  }

  function openRowDetail(row, ds) {
    if (!(dialog instanceof HTMLDialogElement) || !dialogBody) return;
    dialogBody.innerHTML = '';
    const dl = document.createElement('dl');
    dl.className = 'detail-dl';
    for (const [k, v] of Object.entries(row)) {
      const dt = document.createElement('dt');
      dt.textContent = k;
      const dd = document.createElement('dd');
      const colType = resolveColumnType(ds, k, [row]);
      const href = colType === 'url' || k.toLowerCase().includes('enlace') ? safeHref(v) : null;
      if (href) {
        const a = document.createElement('a');
        a.href = href;
        a.target = '_blank';
        a.rel = 'noopener noreferrer';
        a.textContent = 'Abrir enlace ↗';
        dd.appendChild(a);
      } else {
        dd.textContent = formatCellValue(v, colType);
      }
      dl.append(dt, dd);
    }
    dialogBody.appendChild(dl);
    dialog.showModal();
  }

  function populateSelect(preferredId = null) {
    if (!(tableSelect instanceof HTMLSelectElement)) return;
    const subset =
      activeCategory === 'todas'
        ? datasets
        : datasets.filter((d) => d.categoria === activeCategory);
    tableSelect.innerHTML = '';
    for (const ds of subset) {
      const opt = document.createElement('option');
      opt.value = ds.id;
      opt.textContent = `${ds.titulo} (${fmtInt(ds.filas)})`;
      tableSelect.appendChild(opt);
    }
    if (preferredId && subset.some((d) => d.id === preferredId)) {
      tableSelect.value = preferredId;
    }
  }

  async function renderTable() {
    if (!(tableSelect instanceof HTMLSelectElement)) return;
    const seq = ++renderSeq;
    const ds = datasets.find((d) => d.id === tableSelect.value) || datasets[0];
    if (!ds) return;

    if (descEl) descEl.textContent = ds.descripcion;
    if (downloadLink instanceof HTMLAnchorElement) {
      downloadLink.href = dataUrl(ds.archivo);
      downloadLink.download = `${ds.id}.csv`;
    }

    let rows = tableCache.get(ds.id);
    if (!rows) {
      // Prefer sanitized editorial JSON preview while downloadLink serves the untouched raw CSV
      rows = ds.preview ? await fetchJson(ds.preview) : await fetchCsvRaw(ds.archivo);
      tableCache.set(ds.id, rows);
    }
    if (seq !== renderSeq) return;

    const q = searchInput instanceof HTMLInputElement ? norm(searchInput.value).trim() : '';
    const filtered = q
      ? rows.filter((r) => norm(Object.values(r).join(' ')).includes(q))
      : rows;

    if (statusEl) {
      statusEl.textContent = `Mostrando ${fmtInt(Math.min(filtered.length, 150))} de ${fmtInt(filtered.length)} registros (pulse una fila para ver el detalle)`;
    }

    const cols = (ds.columnas_principales || Object.keys(rows[0] || {})).map((colName) => {
      const colType = resolveColumnType(ds, colName, filtered);
      return {
        key: colName,
        label: colName,
        type: colType,
        numeric: colType === 'integer' || colType === 'decimal' || colType === 'year',
        render: (r) => formatCellValue(r[colName], colType),
      };
    });

    renderSortableTable({
      container: '#datos-table-container',
      caption: ds.titulo,
      rows: filtered.slice(0, 150),
      onRowClick: (row) => openRowDetail(row, ds),
      columns: cols,
    });
  }

  const params = new URLSearchParams(window.location.search);
  const initialTabla = params.get('tabla');

  categoryButtons.forEach((btn) => {
    btn.addEventListener('click', () => {
      activeCategory = btn.getAttribute('data-category') || 'todas';
      categoryButtons.forEach((b) =>
        b.setAttribute('aria-selected', b === btn ? 'true' : 'false'),
      );
      populateSelect();
      renderTable();
    });
  });

  tableSelect?.addEventListener('change', renderTable);
  searchInput?.addEventListener('input', renderTable);

  populateSelect(initialTabla);
  await renderTable();
}
