import { format, label, metrics, month, number, sectors, signed, sorted } from './model.js';

export const icon = (name) =>
  `<svg class="icon" aria-hidden="true"><use href="./vendor/icons.svg#${name}"/></svg>`;

export function text(value) {
  return String(value).replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');
}

export const keysFor = (data) => Object.keys(metrics).filter((k) => data.current || !metrics[k].denue);
const priorityKeys = (data, metric) => [metric, ...keysFor(data).filter((k) => k !== metric)];

export function choices(data, metric) {
  const items = (denue) => keysFor(data)
    .filter((k) => Boolean(metrics[k].denue) === denue)
    .map((k) => `<button data-key="${k}" aria-pressed="${k === metric}">
      ${icon(metrics[k].icon)}${metrics[k].label}${k === metric ? icon('check') : ''}
    </button>`).join('');
  return `${data.current ? `<h3>DENUE · ${month(data.current)}</h3>${items(true)}` : ''}
    <h3>Censo 2020</h3>${items(false)}`;
}

function change(delta) {
  const direction = delta > 0 ? 'up' : delta < 0 ? 'down' : 'same';
  return `<span class="change ${direction}">${icon(delta ? `arrow-${direction}-right` : 'minus')}${signed(delta)}</span>`;
}

function note(data, row, key) {
  if (!Number.isFinite(row[key])) return 'Sin información suficiente para este indicador';
  if (key === 'cambio') return `${month(data.previous)} → ${month(data.current)} · cambio neto`;
  if (metrics[key].denue) return `${change(row[key] - row.previous[key])} vs. ${month(data.previous)}`;
  if (key === 'pct_internet') return `${number(row.con_internet)} de ${number(row.viviendas)} viviendas · 2020`;
  if (row !== data.estado && metrics[key].unit === '%') {
    return `${format(key, row[key] - data.estado[key], true)} vs. el estado · 2020`;
  }
  return 'Censo de Población y Vivienda 2020';
}

export function summary({ data, level, metric, selected, scope, rows }) {
  const current = selected || scope;
  const row = current || data.estado;
  const section = Boolean(row.seccion_id);
  const title = section ? `Sección ${row.seccion_id}` : row.nombre_municipio || 'Yucatán';
  const count = current ? data.secciones.filter((s) => s.municipio_id === row.municipio_id).length : data.secciones.length;
  const subtitle = section ? `${text(row.nombre_municipio)} · Yucatán`
    : `${current ? 'Municipio' : `${data.municipios.length} municipios`} <span>·</span> ${number(count)} ${count === 1 ? 'sección' : 'secciones'}`;
  const extra = ['pobtot', 'pct_internet', data.current ? 'total' : 'escolaridad'].filter((k) => k !== metric).slice(0, 2);
  const unit = Number.isFinite(row[metric]) ? metrics[metric].unit || '' : '';
  const value = format(metric, row[metric]);
  const numeric = unit && value.endsWith(unit) ? value.slice(0, -unit.length) : value;
  const context = selected && level === 'secciones' ? `Volver a ${scope ? text(scope.nombre_municipio) : 'secciones'}` : 'Todo Yucatán';
  const rank = selected ? sorted(rows, metric).findIndex((r) => r.id === selected.id) + 1 : 0;
  return `<div class="summary-title">
    ${current ? `<button data-back class="back">${icon('arrow-left')}${context}</button>` : `<div class="eyebrow">${icon('map-pin')}Resumen estatal</div>`}
    <h1>${text(title)}</h1><p>${subtitle}</p>
    </div>
    <div class="primary-stat">
      <div class="stat-label">${icon(metrics[metric].icon)}${metrics[metric].label}</div>
      <strong>${numeric}<small>${unit}</small></strong>
      <div class="note">${note(data, row, metric)}</div>
    </div>
    <div class="secondary-stats">
    ${extra.map((k) => `<button data-key="${k}" title="Ver ${metrics[k].label.toLowerCase()} en el mapa">
      <span>${icon(metrics[k].icon)}${k === 'pct_internet' ? 'Con internet' : metrics[k].label}</span>
      <strong>${format(k, row[k])}</strong>
      <small>${metrics[k].denue ? `DENUE · ${month(data.current)}` : 'Censo 2020'}</small>
    </button>`).join('')}
    </div>
    ${selected ? `<div class="detail-actions">
      ${section ? `<span>${icon('list-ordered')}Lugar ${rank} de ${rows.length}</span>` :
        `<button class="secondary" data-drill>Ver secciones ${icon('arrow-right')}</button>`}
      <button class="secondary" data-compare>${icon('columns-2')}Comparar</button>
    </div>` : ''}`;
}

export function breakdown({ data, metric, selected, rows, level, rankAsc }) {
  if (selected) {
    const business = data.current && metrics[metric].denue;
    const items = business ? Object.keys(sectors).sort((a, b) => selected[b] - selected[a])
      : ['pct_internet', 'pct_pc', 'pct_celular', 'pct_autos', 'pct_pea', 'pct_ocupados', 'escolaridad'];
    return `<h2>${business ? 'Actividad por sector' : 'Perfil censal · 2020'}</h2>
      <div class="sector-list">${items.map((k) => `<button data-key="${k}">
        ${icon(metrics[k].icon)}<span>${metrics[k].label}</span><b>${format(k, selected[k])}</b></button>`).join('')}</div>`;
  }
  const municipal = level === 'municipios';
  const top = sorted(rows, metric, rankAsc).filter((r) => Number.isFinite(r[metric])).slice(0, 5);
  const max = Math.max(...top.map((r) => Math.abs(r[metric])), 0.01);
  return `<div class="ranking-heading"><h2>${municipal ? 'Ranking municipal' : 'Ranking por sección'}</h2>
    <button data-rank title="Cambiar orden">${rankAsc ? 'Menores' : 'Mayores'}${icon(rankAsc ? 'arrow-up' : 'arrow-down')}</button></div>
    <div class="ranking">${top.map((row, i) => {
      const value = row[metric];
      return `<button data-id="${row.id}">
        <span class="position">${String(i + 1).padStart(2, '0')}</span>
        <span class="rank-row"><span>${text(label(row))}</span><b>${format(metric, value)}</b>
          <span class="track"><i class="${value < 0 ? 'negative' : ''}" style="width:${100 * Math.abs(value) / max}%"></i></span>
        </span>${icon('chevron-right')}
      </button>`;
    }).join('')}</div>
    <button class="all" data-table>Ver tabla completa ${icon('arrow-right')}</button>`;
}

export function renderTable({ data, metric, level, scope, sortKey, ascending }, rows) {
  const keys = ['nombre', ...priorityKeys(data, metric)];
  const unit = level === 'municipios' ? 'Municipio' : 'Sección';
  document.querySelector('#all-sections').hidden = !scope;
  document.querySelector('#table-title').textContent = scope?.nombre_municipio || 'Yucatán';
  document.querySelector('#result-count').textContent = rows.length === 1 ? '1 resultado' : `${number(rows.length)} resultados`;
  document.querySelector('#head').innerHTML = `<tr>${keys.map((k) => {
    const active = k === sortKey;
    const direction = ascending ? 'ascending' : 'descending';
    return `<th scope="col" aria-sort="${active ? direction : 'none'}">
      <button data-sort="${k}">${k === 'nombre' ? unit : metrics[k].label}
      ${icon(active ? (ascending ? 'arrow-up' : 'arrow-down') : 'arrow-up-down')}</button></th>`;
  }).join('')}</tr>`;
  document.querySelector('#rows').innerHTML = rows.map((row) =>
    `<tr data-id="${row.id}"><th scope="row"><button>${text(label(row))}${icon('chevron-right')}</button></th>
      ${keys.slice(1).map((key) => `<td>${format(key, row[key])}</td>`).join('')}</tr>`).join('');
  document.querySelector('#empty').hidden = Boolean(rows.length);
  document.querySelector('#table-note').textContent = footnote(data);
}

function footnote(data) {
  return `${data.current ? `DENUE: ${month(data.current)} vs. ${month(data.previous)} · ` : ''}Censo de Población y Vivienda 2020`;
}

export function renderComparison(data, a, b, metric) {
  const keys = priorityKeys(data, metric);
  const delta = (k) => Number.isFinite(a[k]) && Number.isFinite(b[k]) ? a[k] - b[k] : null;
  document.querySelector('#comparison-rows').innerHTML = `<table>
    <thead><tr><th>Indicador</th><th>A</th><th>B</th><th>A − B</th></tr></thead>
    <tbody>${keys.map((k) => `<tr><th scope="row">${metrics[k].label}</th>
      <td>${format(k, a[k])}</td><td>${format(k, b[k])}</td>
      <td>${format(k, delta(k), true)}</td></tr>`).join('')}</tbody></table>`;
  document.querySelector('#comparison-note').textContent = `${footnote(data)}. Las diferencias de porcentajes se expresan en puntos porcentuales (pp).`;
}
