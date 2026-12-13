import { asCsv, closestPeer, joinData, label, matches, metrics, month, normalize, number, sorted } from './model.js';
import { createMap } from './map.js';
import { breakdown, choices, icon, keysFor, renderComparison, renderTable, summary, text } from './views.js';

const $ = (selector) => document.querySelector(selector);
const INTERVAL = 30 * 60_000;
const streamlit = window.parent !== window && location.pathname.includes('/component/');
// El sitio estático publicado recibe nuevos cortes aunque el hosting no vuelva a desplegar.
// En desarrollo HTTP y Streamlit el propio servidor entrega el archivo actualizado.
const published = !streamlit && location.protocol === 'https:' && $('meta[name="atlas-denue"]')?.content;
const state = {
  level: 'municipios', id: '', parent: '', metric: 'total', table: false,
  rankAsc: false, sortKey: 'total', ascending: false,
};
let municipalities, sections, data, map, noticeTimer, revision, refreshTimer, nextCheck;
let results = [], activeResult = -1;

async function fetchData(file, source) {
  const response = await fetch(source || `./data/${file}.json`, {
    cache: 'no-cache', signal: AbortSignal.timeout(20_000), referrerPolicy: 'no-referrer',
  });
  if (!response.ok) throw new Error(`No se pudo cargar ${file}`);
  return response.json();
}

function notify(message) {
  clearTimeout(noticeTimer);
  $('#message').textContent = message;
  $('#message').hidden = false;
  noticeTimer = setTimeout(() => { $('#message').hidden = true; }, 4000);
}

function context() {
  const scope = data.municipios.find((row) => row.id === state.parent);
  const rows = scope ? data.secciones.filter((r) => r.municipio_id === scope.id) : data[state.level];
  const selected = rows.find((row) => row.id === state.id);
  return { ...state, rows, scope, selected, data };
}

function tableRows(rows) {
  const query = $('#filter').value;
  return sorted(query ? rows.filter((r) => matches(r, query)) : rows, state.sortKey, state.ascending);
}

function showTableRows() {
  const ctx = context();
  const rows = tableRows(ctx.rows);
  renderTable(ctx, rows);
  $('.table-scroll').scrollTop = 0;
  $('#download').disabled = !rows.length;
}

function readLink() {
  const params = new URLSearchParams(location.hash.slice(1));
  const level = params.get('nivel') === 'secciones' ? 'secciones' : 'municipios';
  const selected = data[level].find((r) => r.id === params.get('zona'));
  const parent = data.municipios.find((r) => r.id === params.get('municipio'));
  state.level = level;
  state.id = selected?.id || '';
  state.parent = level === 'secciones' ? selected?.municipio_id || parent?.id || '' : '';
  state.metric = keysFor(data).includes(params.get('indicador')) ? params.get('indicador') : keysFor(data)[0];
  state.sortKey = state.metric;
  state.table = params.get('vista') === 'tabla';
}

function saveLink() {
  const params = new URLSearchParams();
  if (state.level === 'secciones') params.set('nivel', state.level);
  if (state.parent) params.set('municipio', state.parent);
  if (state.id) params.set('zona', state.id);
  if (state.metric !== 'total') params.set('indicador', state.metric);
  if (state.table) params.set('vista', 'tabla');
  const url = new URL(location.href);
  url.hash = params.toString();
  history.replaceState(null, '', url);
}

function render(recenter = false) {
  const ctx = context();
  $('#summary').innerHTML = summary(ctx);
  $('#breakdown').innerHTML = breakdown(ctx);
  $('#layer-label').textContent = metrics[state.metric].label;
  $('#choices').innerHTML = choices(data, state.metric);
  for (const button of document.querySelectorAll('[data-level]')) {
    button.setAttribute('aria-pressed', button.dataset.level === state.level);
  }
  $('#explore').setAttribute('aria-pressed', !state.table);
  $('#show-table').setAttribute('aria-pressed', state.table);
  $('#map-view').hidden = state.table;
  $('#table-view').hidden = !state.table;
  document.body.classList.toggle('table-mode', state.table);
  $('#download').disabled = false;
  $('#download').title = `Exportar CSV · ${state.table ? 'tabla filtrada' : ctx.selected ? label(ctx.selected) : state.level}`;
  if (state.table) showTableRows();
  else map.draw(ctx.rows, state.metric, state.level, state.id, recenter);
  saveLink();
}

function navigate(changes) {
  Object.assign(state, changes);
  $('#filter').value = '';
  $('.panel').scrollTop = 0;
  toggleExpanded(false);
  closeSearch(true);
  render(true);
  if (matchMedia('(max-width: 760px)').matches) window.scrollTo({ top: 0, behavior: 'instant' });
}

function select(row) {
  navigate({
    level: row.seccion_id ? 'secciones' : 'municipios',
    id: row.id, parent: row.seccion_id ? row.municipio_id : '', table: false,
  });
}

function setLevel(level) {
  if (level === state.level) return;
  const drill = level === 'secciones';
  navigate({ level, id: drill ? '' : state.parent, parent: drill ? state.id : '' });
}

function setMetric(metric) {
  state.metric = state.sortKey = metric;
  state.rankAsc = state.ascending = false;
  render();
  $('.panel').scrollTop = 0;
  $('.table-scroll').scrollLeft = 0;
}

function toggleExpanded(expanded) {
  $('#stage').classList.toggle('expanded', expanded);
  $('#expand').innerHTML = icon(expanded ? 'minimize' : 'maximize');
  $('#expand').title = expanded ? 'Restaurar mapa' : 'Ampliar mapa';
  $('#expand').setAttribute('aria-label', $('#expand').title);
}

function setChoices(open) {
  $('#choices').hidden = !open;
  $('#layer').setAttribute('aria-expanded', open);
  if (open) $('#choices [aria-pressed=true]').focus();
}

function closeSearch(clear = false) {
  $('#suggestions').hidden = true;
  $('#search').setAttribute('aria-expanded', 'false');
  $('#search').removeAttribute('aria-activedescendant');
  activeResult = -1;
  if (clear) {
    $('#search').value = '';
    $('#clear').hidden = true;
    $('#search').blur();
  }
}

function search() {
  const query = normalize($('#search').value);
  $('#clear').hidden = !query;
  if (!query) return closeSearch();
  const exact = query.replace(/^#/, '').padStart(4, '0');
  const areas = data.municipios.filter((r) => matches(r, query));
  const local = data.secciones.filter((r) => matches(r, query));
  local.sort((a, b) => Number(b.id === exact) - Number(a.id === exact));
  results = [...areas, ...local].slice(0, 8);
  activeResult = -1;
  $('#suggestions').innerHTML = results.length ? results.map((r, i) =>
    `<button role="option" aria-selected="false" tabindex="-1" id="result-${i}" data-result="${i}">
       ${icon(r.seccion_id ? 'map' : 'map-pin')}${text(label(r))}<small>${r.seccion_id ? 'Sección' : 'Municipio'}</small>
     </button>`).join('') : '<p>No se encontraron territorios.</p>';
  $('#suggestions').hidden = false;
  $('#search').setAttribute('aria-expanded', 'true');
  $('#search').removeAttribute('aria-activedescendant');
}

function searchKey(event) {
  if ($('#suggestions').hidden || !results.length) return;
  if (event.key === 'Enter') {
    event.preventDefault();
    select(results[Math.max(activeResult, 0)]);
  } else if (['ArrowUp', 'ArrowDown'].includes(event.key)) {
    event.preventDefault();
    const direction = event.key === 'ArrowUp' ? -1 : 1;
    activeResult = activeResult < 0 ? (direction === 1 ? 0 : results.length - 1)
      : (activeResult + direction + results.length) % results.length;
    $('#search').setAttribute('aria-activedescendant', `result-${activeResult}`);
    $('#suggestions').querySelectorAll('button').forEach((b, i) => b.setAttribute('aria-selected', activeResult === i));
    $(`#result-${activeResult}`).scrollIntoView({ block: 'nearest' });
  }
}

function openComparison() {
  const { selected, rows } = context();
  const ranked = sorted(rows, state.metric);
  const first = selected || ranked[0];
  // Con una selección, sugerir un territorio de tamaño similar dentro del mismo ámbito.
  // Si el municipio solo tiene una sección, ampliar la búsqueda al resto del estado.
  const second = !selected && ranked[1] ? ranked[1]
    : closestPeer(first, rows.length > 1 ? rows : data[state.level], state.metric);
  $('#compare-title').textContent = `Comparar ${state.level}`;
  const options = sorted(data[state.level], 'nombre', true)
    .map((r) => `<option value="${r.id}">${text(label(r))}</option>`).join('');
  $('#first').innerHTML = $('#second').innerHTML = options;
  $('#first').value = first.id;
  $('#second').value = second.id;
  updateComparison();
  $('#comparison').showModal();
  $('#comparison-rows').scrollTop = 0;
}

function updateComparison() {
  const a = data[state.level].find((r) => r.id === $('#first').value);
  const b = data[state.level].find((r) => r.id === $('#second').value);
  for (const option of $('#first').options) option.disabled = option.value === b.id;
  for (const option of $('#second').options) option.disabled = option.value === a.id;
  renderComparison(data, a, b, state.metric);
}

function download() {
  const ctx = context();
  const rows = state.table ? tableRows(ctx.rows) : ctx.selected ? [ctx.selected] : ctx.rows;
  const link = document.createElement('a');
  const blob = new Blob([asCsv(rows, data)], { type: 'text/csv;charset=utf-8' });
  link.href = URL.createObjectURL(blob);
  link.download = `yucatan-${state.level}-${data.current || '2020'}.csv`;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  notify(`${number(rows.length)} ${rows.length === 1 ? 'registro exportado' : 'registros exportados'}`);
}

function handleClick(event) {
  const target = event.target;
  if (!target.closest('.finder')) closeSearch();
  if (!target.closest('#layer-control')) setChoices(false);
  const button = target.closest('tr[data-id]') || target.closest('button');
  if (!button) return;
  const action = button.dataset;
  if (action.level) setLevel(action.level);
  if (action.key) {
    if (!$('#choices').hidden) {
      setChoices(false);
      $('#layer').focus();
    }
    setMetric(action.key);
  }
  if (action.id) select(data[state.level].find((r) => r.id === action.id));
  if ('result' in action) select(results[action.result]);
  if ('sources' in action) $('#sources').showModal();
  if ('close' in action) button.closest('dialog').close();
  if ('compare' in action) openComparison();
  if ('drill' in action) setLevel('secciones');
  if ('back' in action) {
    if (state.id && state.level === 'secciones') navigate({ id: '' });
    else navigate({ id: '', parent: '', level: 'municipios' });
  }
  if ('rank' in action) {
    state.rankAsc = !state.rankAsc;
    $('#breakdown').innerHTML = breakdown(context());
    $('[data-rank]').focus({ preventScroll: true });
  }
  if ('table' in action) {
    state.sortKey = state.metric;
    state.ascending = state.rankAsc;
    navigate({ table: true });
  }
  if (action.sort) {
    state.ascending = action.sort === state.sortKey ? !state.ascending : action.sort === 'nombre';
    state.sortKey = action.sort;
    showTableRows();
    $(`[data-sort="${state.sortKey}"]`).focus({ preventScroll: true });
  }
}

function bind() {
  document.addEventListener('click', handleClick);
  document.addEventListener('keydown', (event) => {
    if ($('dialog[open]')) return;
    if (event.key === 'Escape') {
      if (!$('#choices').hidden) { setChoices(false); $('#layer').focus(); }
      else if (document.activeElement === $('#search')) closeSearch(true);
      else toggleExpanded(false);
    }
    if (event.key === '/' && !event.ctrlKey && !event.metaKey && !event.target.matches('input')) {
      event.preventDefault();
      toggleExpanded(false);
      $('#search').focus();
    }
  });
  $('#home').onclick = (event) => {
    event.preventDefault();
    navigate({ level: 'municipios', id: '', parent: '', table: false });
  };
  $('#explore').onclick = () => navigate({ table: false });
  $('#show-table').onclick = () => navigate({ table: true });
  $('#all-sections').onclick = () => navigate({ id: '', parent: '' });
  $('#compare').onclick = openComparison;
  $('#first').onchange = $('#second').onchange = updateComparison;
  $('#expand').onclick = () => toggleExpanded(!$('#stage').classList.contains('expanded'));
  $('#download').onclick = download;
  $('#refresh').onclick = () => refresh(true);
  $('#layer').onclick = () => setChoices($('#choices').hidden);
  $('#search').oninput = $('#search').onfocus = search;
  $('#search').onkeydown = searchKey;
  $('#suggestions').onmousedown = (event) => event.preventDefault();
  $('#filter').oninput = showTableRows;
  $('#clear').onclick = () => { closeSearch(true); $('#search').focus(); };
  $('.finder').addEventListener('focusout', (e) => {
    if (!$('.finder').contains(e.relatedTarget)) closeSearch();
  });
  document.querySelectorAll('dialog').forEach((dialog) => {
    dialog.onclick = (event) => {
      if (event.target === dialog) dialog.close();
    };
  });
}

function updateStatus(failed) {
  $('.status').classList.toggle('warning', failed);
  $('#edition').textContent = data.current ? `DENUE · ${month(data.current)}` : 'Solo Censo 2020';
  $('#release-info').innerHTML = data.current ? `<p><strong>${number(data.estado.total)} establecimientos</strong> al ${Number(data.current.slice(-2))} ${month(data.current)}.
    Comparación con el ${Number(data.previous.slice(-2))} ${month(data.previous)}.
    Hay ${number(data.missing)} registros fuera de los polígonos, incluidos solo en los totales municipales y estatal.</p>` : '';
}

function scheduleCheck() {
  clearTimeout(refreshTimer);
  if (document.hidden) return;
  const remaining = nextCheck - Date.now();
  if (remaining <= 0) refresh();
  else refreshTimer = setTimeout(scheduleCheck, remaining);
}

async function refresh(manual = false) {
  if ($('#refresh').disabled || document.hidden) return;
  $('#refresh').disabled = true;
  $('#refresh-result').textContent = 'Revisando…';
  try {
    const release = await fetchData('denue', published);
    if (!release || (data.current && release.actual.fecha < data.current)) throw new Error('Corte obsoleto');
    const payload = JSON.stringify(release);
    // El INEGI puede corregir cifras sin cambiar la fecha. No interrumpir la tabla si nada cambió.
    if (payload !== revision) {
      data = joinData(municipalities, sections, release);
      revision = payload;
      render();
      if ($('#comparison').open) updateComparison();
      $('#refresh-result').textContent = 'Directorio actualizado.';
      if (!manual) notify('Se actualizó el directorio de establecimientos.');
    } else {
      $('#refresh-result').textContent = 'La edición publicada es la misma.';
    }
    updateStatus(false);
  } catch {
    updateStatus(true);
    const message = 'No se pudo consultar el DENUE. Se conservan los datos en pantalla.';
    $('#refresh-result').textContent = message;
    if (!manual) notify(message);
  } finally {
    $('#refresh').disabled = false;
    nextCheck = Date.now() + INTERVAL;
    scheduleCheck();
  }
}

async function start() {
  const [municipal, local, background, denue] = await Promise.all([
    fetchData('municipios'), fetchData('yucatan_viral'), fetchData('contexto').catch(() => null),
    fetchData('denue').catch(() => null),
  ]);
  if (municipal.features.length !== 106 || local.features.length !== 1122) throw new Error('Censo incompleto');
  municipalities = municipal;
  sections = local;
  try {
    data = joinData(municipal, local, denue);
    revision = JSON.stringify(denue);
  } catch {
    data = joinData(municipal, local, null);
  }
  if (!data.current && !published) notify('DENUE no disponible. Puedes consultar el Censo 2020.');
  readLink();
  updateStatus(!data.current);
  map = createMap(background, data.municipios, select);
  render(true);
  bind();
  $('#loading').hidden = true;
  nextCheck = published ? 0 : Date.now() + INTERVAL;
  document.addEventListener('visibilitychange', scheduleCheck);
  scheduleCheck();
}

// El mismo directorio público funciona como componente local de Streamlit.
if (streamlit) {
  window.parent.postMessage({ isStreamlitMessage: true, type: 'streamlit:componentReady', apiVersion: 1 }, location.origin);
}
start().catch((error) => {
  console.error(error);
  $('#loading-text').textContent = 'No se pudo cargar el mapa. Comprueba que el servidor esté disponible.';
  $('#retry').hidden = false;
  $('#retry').onclick = () => location.reload();
});
