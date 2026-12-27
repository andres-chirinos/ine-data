import { fetchJson, getBaseUrl } from './runtime.js';

function normalize(str) {
  return String(str ?? '')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase();
}

export function initGlobalSearch({ dialog, input, statusEl, resultsEl }) {
  let index = null;

  async function ensureIndex() {
    if (index) return index;
    index = await fetchJson('search_index.json');
    return index;
  }

  function renderResults(query) {
    if (!index || !resultsEl || !statusEl) return;
    const base = getBaseUrl();
    const q = normalize(query).trim();
    const tokens = q ? q.split(/\s+/) : [];
    const matches = tokens.length
      ? index.filter((item) => {
          const hay = normalize(`${item.tipo} ${item.titulo} ${item.subtitulo}`);
          return tokens.every((t) => hay.includes(t));
        })
      : index.slice(0, 12);

    const shown = matches.slice(0, 24);
    statusEl.textContent = q
      ? `${matches.length} coincidencias para «${query.trim()}»`
      : 'Accesos rápidos a familias, departamentos, estudios y tablas';

    resultsEl.innerHTML = '';
    if (!shown.length) {
      const li = document.createElement('li');
      li.className = 'ojs-status';
      li.style.padding = '12px 14px';
      li.textContent = 'Sin resultados para esta consulta.';
      resultsEl.appendChild(li);
      return;
    }

    for (const item of shown) {
      const li = document.createElement('li');
      const a = document.createElement('a');
      a.className = 'search-result-link';
      a.href = `${base}${item.href}`;

      const kind = document.createElement('span');
      kind.className = 'search-result-kind';
      kind.textContent = item.tipo;

      const title = document.createElement('span');
      title.className = 'search-result-title';
      title.textContent = item.titulo;

      const sub = document.createElement('span');
      sub.className = 'search-result-sub';
      sub.textContent = item.subtitulo;

      a.append(kind, title, sub);
      li.appendChild(a);
      resultsEl.appendChild(li);
    }
  }

  dialog.addEventListener('ine:search-open', async () => {
    await ensureIndex();
    renderResults(input instanceof HTMLInputElement ? input.value : '');
  });

  if (input instanceof HTMLInputElement) {
    input.addEventListener('input', async () => {
      await ensureIndex();
      renderResults(input.value);
    });
  }
}
