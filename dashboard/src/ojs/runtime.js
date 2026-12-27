import { Runtime } from '@observablehq/runtime';
import { Inspector } from '@observablehq/inspector';
import { Library } from '@observablehq/stdlib';
import * as Plot from '@observablehq/plot';
import * as Inputs from '@observablehq/inputs';
import * as d3 from 'd3';
import '@observablehq/inputs/dist/index.css';

export const PALETTE = {
  primary: '#1D4E6E',
  primaryDark: '#143850',
  green: '#4A7C59',
  accent: '#C27D2C',
  danger: '#B84A39',
  purple: '#6B5B8A',
  cyan: '#3D7A8A',
  dark: '#16181A',
  slate: '#5A626A',
  muted: '#848C94',
  light: '#E4E2DC',
  grid: '#EAE8E1',
};

export const CATEGORICAL = [
  '#1D4E6E',
  '#B84A39',
  '#C27D2C',
  '#4A7C59',
  '#6B5B8A',
  '#3D7A8A',
  '#8E6B4F',
  '#7A828A',
  '#A3AAB0',
];

export const PLOT_STYLE = {
  background: 'transparent',
  color: '#16181A',
  fontSize: '12px',
  fontFamily: "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
};

const COLLATOR = new Intl.Collator('es', { numeric: true, sensitivity: 'base' });

export function getBaseUrl() {
  const raw =
    (typeof document !== 'undefined' && document.body?.dataset?.base) || '/';
  return raw.endsWith('/') ? raw : `${raw}/`;
}

export function dataUrl(relPath) {
  const clean = String(relPath ?? '').replace(/^\/+/, '');
  return `${getBaseUrl()}data/${clean}`;
}

export function resolveEl(target) {
  if (!target) return null;
  if (typeof target === 'string') return document.querySelector(target);
  return target;
}

export function createOjsModule() {
  const builtins = Object.assign(new Library(), {
    Plot: () => Plot,
    Inputs: () => Inputs,
    d3: () => d3,
  });
  const runtime = new Runtime(builtins);
  const main = runtime.module();
  main.define('baseUrl', () => getBaseUrl());
  return { runtime, main, Plot, Inputs, d3 };
}

const _moduleVars = new WeakMap();

export function defineChart(main, name, target, fn, deps = []) {
  const el = resolveEl(target);
  if (!el) return null;
  let registry = _moduleVars.get(main);
  if (!registry) {
    registry = new Map();
    _moduleVars.set(main, registry);
  }
  const prev = registry.get(name);
  if (prev && typeof prev.delete === 'function') {
    prev.delete();
  }
  el.innerHTML = '';
  const variable = main.variable(Inspector.into(el)()).define(name, deps, fn);
  registry.set(name, variable);
  return variable;
}

export function defineResponsiveWidth(
  main,
  target,
  minWidth = 300,
  maxWidth = 1140,
) {
  const el = resolveEl(target);
  const clamp = (w) =>
    Math.max(minWidth, Math.min(maxWidth, Math.floor(w || 820)));
  return main.define('width', ['Generators'], (Generators) =>
    Generators.observe((notify) => {
      let timer = null;
      const measure = () => {
        const w = el ? el.getBoundingClientRect().width : window.innerWidth - 64;
        notify(clamp(w));
      };
      measure();
      const ro =
        typeof ResizeObserver !== 'undefined' && el
          ? new ResizeObserver(() => {
              clearTimeout(timer);
              timer = setTimeout(measure, 100);
            })
          : null;
      if (ro && el) ro.observe(el);
      const onResize = () => {
        clearTimeout(timer);
        timer = setTimeout(measure, 100);
      };
      window.addEventListener('resize', onResize);
      return () => {
        clearTimeout(timer);
        if (ro) ro.disconnect();
        window.removeEventListener('resize', onResize);
      };
    }),
  );
}

export async function fetchJson(relPath) {
  const url = dataUrl(relPath);
  const res = await fetch(url);
  if (!res.ok) throw new Error(`HTTP ${res.status} al cargar ${url}`);
  return res.json();
}

export async function fetchCsvRaw(relPath) {
  return d3.csv(dataUrl(relPath));
}

export function fmtInt(v) {
  if (v === null || v === undefined || !Number.isFinite(Number(v))) return '—';
  return Math.round(Number(v)).toLocaleString('es-BO');
}

export function fmtDec(v, digits = 2) {
  if (v === null || v === undefined || !Number.isFinite(Number(v))) return '—';
  return Number(v).toLocaleString('es-BO', {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
}

export function safeHref(url) {
  if (url === null || url === undefined) return null;
  const s = String(url).trim();
  if (!s || s === 'NA') return null;
  for (let i = 0; i < s.length; i += 1) {
    const code = s.charCodeAt(i);
    if (code <= 0x1f || code === 0x7f) return null;
  }
  if (s.startsWith('//') || s.startsWith('/\\')) return null;
  if (
    s.startsWith('/') ||
    s.startsWith('./') ||
    s.startsWith('../') ||
    s.startsWith('#') ||
    s.startsWith('?')
  ) {
    return s;
  }
  try {
    const parsed = new URL(s);
    if (parsed.protocol === 'http:' || parsed.protocol === 'https:') {
      return parsed.href;
    }
    return null;
  } catch {
    return null;
  }
}

/**
 * Progressive light-dismiss fallback for browsers without native <dialog closedby="any">
 * (per Modern Web Guidance dialog / light-dismiss-a-dialog).
 */
export function attachDialogLightDismiss(dialog) {
  if (!(dialog instanceof HTMLDialogElement)) return;
  if ('closedBy' in HTMLDialogElement.prototype) return;

  const isOutside = (event) => {
    const rect = dialog.getBoundingClientRect();
    return (
      event.clientX < rect.left ||
      event.clientX > rect.right ||
      event.clientY < rect.top ||
      event.clientY > rect.bottom
    );
  };

  let pressedOutside = false;
  dialog.addEventListener('pointerdown', (event) => {
    pressedOutside = isOutside(event);
  });
  dialog.addEventListener('pointerup', (event) => {
    if (pressedOutside && isOutside(event) && dialog.open) {
      dialog.close();
    }
    pressedOutside = false;
  });
}

/**
 * Accessible sortable table builder (per Modern Web Guidance sortable-table & responsive-table).
 * Uses <th scope="col"><button type="button" aria-description="Ordenable">, aria-sort on <th>,
 * Intl.Collator, DOM row reordering (moveBefore fallback to appendChild), and keyboard-scrollable region.
 */
export function renderSortableTable({
  container,
  caption,
  columns,
  rows,
  onRowClick = null,
  isRowSelected = null,
}) {
  const el = resolveEl(container);
  if (!el) return;
  el.innerHTML = '';

  const captionId = `cap-${Math.random().toString(36).slice(2, 9)}`;
  const region = document.createElement('div');
  region.className = 'obs-table-wrap';
  region.tabIndex = 0;
  region.setAttribute('role', 'region');
  region.setAttribute('aria-labelledby', captionId);

  const status = document.createElement('div');
  status.className = 'sr-only';
  status.setAttribute('role', 'status');

  const table = document.createElement('table');
  table.className = 'obs-table';

  const capEl = document.createElement('caption');
  capEl.id = captionId;
  capEl.className = 'sr-only';
  capEl.textContent = caption;
  table.appendChild(capEl);

  const thead = document.createElement('thead');
  const headRow = document.createElement('tr');
  columns.forEach((col, colIdx) => {
    const th = document.createElement('th');
    th.scope = 'col';
    const isNumCol = Boolean(
      col.numeric || col.type === 'integer' || col.type === 'decimal' || col.type === 'year',
    );
    if (isNumCol) th.classList.add('is-num');
    th.dataset.type = col.type === 'year' ? 'year' : isNumCol ? 'number' : 'string';

    if (col.sortable !== false) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'th-sort-btn';
      btn.setAttribute('aria-description', 'Ordenable');
      btn.textContent = col.label;
      const icon = document.createElement('span');
      icon.setAttribute('aria-hidden', 'true');
      icon.className = 'sort-indicator';
      btn.appendChild(icon);
      btn.addEventListener('click', () => sortBy(colIdx, th, btn));
      th.appendChild(btn);
    } else {
      th.textContent = col.label;
    }
    headRow.appendChild(th);
  });
  thead.appendChild(headRow);
  table.appendChild(thead);

  const tbody = document.createElement('tbody');
  rows.forEach((row) => {
    const tr = document.createElement('tr');
    if (typeof isRowSelected === 'function' && isRowSelected(row)) {
      tr.classList.add('is-selected');
    }
    if (onRowClick) {
      tr.style.cursor = 'pointer';
      tr.tabIndex = 0;
      tr.addEventListener('click', () => onRowClick(row));
      tr.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          onRowClick(row);
        }
      });
    }
    columns.forEach((col) => {
      const td = document.createElement('td');
      const isNumCol = Boolean(
        col.numeric || col.type === 'integer' || col.type === 'decimal' || col.type === 'year',
      );
      if (isNumCol) td.classList.add('is-num');
      const raw = typeof col.value === 'function' ? col.value(row) : row[col.key];
      if (raw !== null && raw !== undefined) {
        td.dataset.value = String(raw);
      }
      if (typeof col.render === 'function') {
        const rendered = col.render(row);
        if (rendered instanceof Node) {
          td.appendChild(rendered);
        } else {
          td.textContent = String(rendered ?? '—');
        }
      } else if (col.type === 'year') {
        td.textContent = String(raw ?? '—');
      } else if (col.type === 'decimal') {
        td.textContent = fmtDec(raw);
      } else {
        td.textContent = col.numeric || col.type === 'integer' ? fmtInt(raw) : String(raw ?? '—');
      }
      tr.appendChild(td);
    });
    tbody.appendChild(tr);
  });
  table.appendChild(tbody);

  function sortBy(colIdx, activeTh, btn) {
    const direction =
      activeTh.getAttribute('aria-sort') === 'ascending' ? 'descending' : 'ascending';
    for (const cell of headRow.cells) cell.removeAttribute('aria-sort');
    activeTh.setAttribute('aria-sort', direction);

    const factor = direction === 'ascending' ? 1 : -1;
    const colType = activeTh.dataset.type;
    const ordered = [...tbody.rows].sort((a, b) => {
      const av = a.cells[colIdx]?.dataset.value ?? a.cells[colIdx]?.textContent?.trim() ?? '';
      const bv = b.cells[colIdx]?.dataset.value ?? b.cells[colIdx]?.textContent?.trim() ?? '';
      if (colType === 'year') {
        const an = Number.parseInt(av, 10);
        const bn = Number.parseInt(bv, 10);
        const aOk = Number.isFinite(an);
        const bOk = Number.isFinite(bn);
        if (!aOk && !bOk) return factor * COLLATOR.compare(av, bv);
        if (!aOk) return 1;
        if (!bOk) return -1;
        if (an !== bn) return factor * (an - bn);
        return factor * COLLATOR.compare(av, bv);
      }
      if (colType === 'number') {
        const an = Number(av);
        const bn = Number(bv);
        const aOk = Number.isFinite(an);
        const bOk = Number.isFinite(bn);
        if (!aOk && !bOk) return 0;
        if (!aOk) return 1;
        if (!bOk) return -1;
        return factor * (an - bn);
      }
      return factor * COLLATOR.compare(av, bv);
    });

    for (const tr of ordered) {
      if (typeof tbody.moveBefore === 'function') {
        tbody.moveBefore(tr, null);
      } else {
        tbody.appendChild(tr);
      }
    }
    status.textContent = `Ordenado por ${btn.textContent?.trim()}, ${
      direction === 'ascending' ? 'ascendente' : 'descendente'
    }, ${ordered.length} filas`;
  }

  region.appendChild(table);
  el.appendChild(status);
  el.appendChild(region);
}

function ringSignedArea(ring) {
  let area = 0;
  for (let i = 0; i < ring.length - 1; i++) {
    const [x1, y1] = ring[i];
    const [x2, y2] = ring[i + 1];
    area += x1 * y2 - x2 * y1;
  }
  return area / 2;
}

function rewindPolygonCoords(rings) {
  return rings.map((ring, idx) => {
    const copy = ring.map((pt) => [pt[0], pt[1]]);
    const area = ringSignedArea(copy);
    if ((idx === 0 && area > 0) || (idx > 0 && area < 0)) {
      copy.reverse();
    }
    return copy;
  });
}

function rewindGeometry(geometry) {
  if (!geometry) return geometry;
  if (geometry.type === 'Polygon') {
    return { ...geometry, coordinates: rewindPolygonCoords(geometry.coordinates) };
  }
  if (geometry.type === 'MultiPolygon') {
    return {
      ...geometry,
      coordinates: geometry.coordinates.map(rewindPolygonCoords),
    };
  }
  return geometry;
}

export function rewindForD3Geo(geojson) {
  if (!geojson || typeof geojson !== 'object') return geojson;
  if (geojson.type === 'FeatureCollection') {
    return {
      ...geojson,
      features: geojson.features.map((f) => ({
        ...f,
        geometry: rewindGeometry(f.geometry),
      })),
    };
  }
  if (geojson.type === 'Feature') {
    return {
      ...geojson,
      geometry: rewindGeometry(geojson.geometry),
    };
  }
  return rewindGeometry(geojson);
}
