import {
  PALETTE,
  PLOT_STYLE,
  attachDialogLightDismiss,
  createOjsModule,
  defineChart,
  defineResponsiveWidth,
  fetchJson,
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

export async function mountCatalogo() {
  const [summary, estudios, materiales] = await Promise.all([
    fetchJson('summary.json'),
    fetchJson('catalogo_anda.json'),
    fetchJson('materiales_anda.json'),
  ]);

  const tabEstudios = document.getElementById('cat-tab-estudios');
  const tabMateriales = document.getElementById('cat-tab-materiales');
  const filterGroup = document.getElementById('cat-access-filter');
  const searchInput = document.getElementById('cat-search-input');
  const statusEl = document.getElementById('cat-status');
  const dialog = document.getElementById('cat-detail-dialog');
  const dialogTitle = document.getElementById('cat-detail-title');
  const dialogBody = document.getElementById('cat-detail-body');

  if (dialog instanceof HTMLDialogElement) {
    attachDialogLightDismiss(dialog);
    const closeBtn = dialog.querySelector('[data-dialog-close]');
    if (closeBtn) closeBtn.addEventListener('click', () => dialog.close());
    dialog.addEventListener('close', () => {
      dialog.returnValue = '';
    });
  }

  // Collections bar chart
  const { main } = createOjsModule();
  defineResponsiveWidth(main, '#cat-collections-chart', 280, 1080);
  defineChart(
    main,
    'collectionsChart',
    '#cat-collections-chart',
    (Plot, width) =>
      Plot.plot({
        width,
        height: 210,
        marginLeft: Math.min(180, Math.max(120, Math.floor(width * 0.3))),
        marginRight: 40,
        marginTop: 8,
        marginBottom: 28,
        style: PLOT_STYLE,
        x: { label: 'Estudios registrados', grid: true },
        y: { label: null },
        marks: [
          Plot.barX(summary.colecciones, {
            x: 'estudios',
            y: 'coleccion',
            sort: { y: '-x' },
            fill: PALETTE.primary,
            rx: 2,
            tip: true,
          }),
          Plot.text(summary.colecciones, {
            x: 'estudios',
            y: 'coleccion',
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

  let activeTab = 'estudios';
  const params = new URLSearchParams(window.location.search);
  const initialQ = params.get('q') || '';
  if (searchInput instanceof HTMLInputElement && initialQ) {
    searchInput.value = initialQ;
  }

  function openStudyDetail(row) {
    if (!(dialog instanceof HTMLDialogElement) || !dialogBody || !dialogTitle) return;
    dialogTitle.textContent = 'Detalle';
    dialogBody.innerHTML = '';

    const dl = document.createElement('dl');
    dl.className = 'detail-dl';
    const fields = [
      ['Título', row.titulo],
      ['Código', row.codigo],
      ['Colección', row.coleccion],
      ['Período', row.periodo],
      ['Modalidad de acceso', `${row.acceso} (${row.grupo})`],
      ['Cobertura', row.cobertura],
      ['Unidad de análisis', row.unidad],
      ['Variables documentadas', fmtInt(row.variables)],
      ['Materiales públicos', fmtInt(row.materiales)],
      ['Cómo obtenerlo', row.accion || 'Consultar ficha oficial'],
      ['Resumen', row.resumen || 'Sin resumen registrado'],
    ];
    for (const [label, value] of fields) {
      const dt = document.createElement('dt');
      dt.textContent = label;
      const dd = document.createElement('dd');
      dd.textContent = String(value);
      dl.append(dt, dd);
    }

    const linkHref = safeHref(row.url_ficha);
    if (linkHref) {
      const dt = document.createElement('dt');
      dt.textContent = 'Ficha oficial';
      const dd = document.createElement('dd');
      const a = document.createElement('a');
      a.href = linkHref;
      a.target = '_blank';
      a.rel = 'noopener noreferrer';
      a.textContent = 'Abrir ficha institucional ↗';
      dd.appendChild(a);
      dl.append(dt, dd);
    }

    dialogBody.appendChild(dl);
    dialog.showModal();
  }

  function render() {
    const q = searchInput instanceof HTMLInputElement ? norm(searchInput.value).trim() : '';
    const grp = filterGroup instanceof HTMLSelectElement ? filterGroup.value : 'todos';

    if (tabEstudios && tabMateriales) {
      tabEstudios.setAttribute('aria-selected', activeTab === 'estudios' ? 'true' : 'false');
      tabMateriales.setAttribute('aria-selected', activeTab === 'materiales' ? 'true' : 'false');
    }
    if (filterGroup instanceof HTMLSelectElement) {
      filterGroup.disabled = activeTab !== 'estudios';
    }

    if (activeTab === 'estudios') {
      const filtered = estudios.filter((row) => {
        if (grp !== 'todos' && row.grupo.toLowerCase() !== grp) return false;
        if (!q) return true;
        return norm(`${row.codigo} ${row.titulo} ${row.coleccion} ${row.acceso} ${row.cobertura}`).includes(q);
      });
      if (statusEl) {
        statusEl.textContent = `${fmtInt(filtered.length)} de ${fmtInt(estudios.length)} estudios (pulse una fila para ver la ficha completa)`;
      }
      renderSortableTable({
        container: '#cat-table-container',
        caption: `Catálogo de ${fmtInt(estudios.length)} estudios estadísticos nacionales`,
        rows: filtered,
        onRowClick: openStudyDetail,
        columns: [
          { key: 'codigo', label: 'Código' },
          { key: 'titulo', label: 'Estudio' },
          { key: 'coleccion', label: 'Colección' },
          { key: 'periodo', label: 'Período' },
          {
            key: 'acceso',
            label: 'Acceso',
            render: (row) => {
              const span = document.createElement('span');
              span.className = `badge ${row.grupo === 'Libre' ? 'badge-ok' : 'badge-warn'}`;
              span.textContent = row.acceso;
              return span;
            },
          },
          { key: 'variables', label: 'Variables', numeric: true },
          { key: 'materiales', label: 'Materiales', numeric: true },
        ],
      });
    } else {
      const filtered = materiales.filter((row) => {
        if (!q) return true;
        return norm(`${row.codigo} ${row.estudio} ${row.titulo} ${row.seccion} ${row.formato}`).includes(q);
      });
      if (statusEl) {
        statusEl.textContent = `${fmtInt(filtered.length)} de ${fmtInt(materiales.length)} cuestionarios y documentos técnicos públicos`;
      }
      renderSortableTable({
        container: '#cat-table-container',
        caption: 'Cuestionarios y documentación técnica de estudios nacionales',
        rows: filtered.slice(0, 200),
        columns: [
          { key: 'codigo', label: 'Código' },
          { key: 'estudio', label: 'Estudio' },
          { key: 'titulo', label: 'Documento' },
          { key: 'seccion', label: 'Sección' },
          { key: 'formato', label: 'Formato' },
          {
            key: 'url',
            label: 'Descarga',
            sortable: false,
            render: (row) => {
              const href = safeHref(row.url);
              if (!href) return '—';
              const a = document.createElement('a');
              a.href = href;
              a.target = '_blank';
              a.rel = 'noopener noreferrer';
              a.textContent = 'Abrir ↗';
              return a;
            },
          },
        ],
      });
    }
  }

  tabEstudios?.addEventListener('click', () => {
    activeTab = 'estudios';
    render();
  });
  tabMateriales?.addEventListener('click', () => {
    activeTab = 'materiales';
    render();
  });
  filterGroup?.addEventListener('change', render);
  searchInput?.addEventListener('input', render);

  render();
}
