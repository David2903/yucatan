// Catálogo compartido por mapa, fichas, comparador, tabla y CSV.
export const sectors = {
  comercio: ['Comercio', 'store'],
  manufacturas: ['Manufacturas', 'factory'],
  alojamiento_comida: ['Alojamiento y alimentos', 'utensils'],
  salud: ['Salud y asistencia social', 'heart-pulse'],
  educacion: ['Servicios educativos', 'graduation-cap'],
  profesionales: ['Servicios profesionales', 'briefcase-business'],
  otros: ['Otros sectores', 'building-2'],
};

export const metrics = {
  total: { label: 'Establecimientos', icon: 'store', denue: true },
  cambio: { label: 'Cambio de establecimientos', icon: 'trending-up', denue: true },
  ...Object.fromEntries(Object.entries(sectors).map(([key, [label, icon]]) => [key, { label, icon, denue: true }])),
  pobtot: { label: 'Población', icon: 'users' },
  densidad_pob: { label: 'Densidad de población', icon: 'map-pin', unit: ' hab/km²' },
  viviendas: { label: 'Viviendas con información', icon: 'house' },
  pct_internet: { label: 'Viviendas con internet', icon: 'wifi', unit: '%' },
  pct_pc: { label: 'Con computadora o tablet', icon: 'monitor', unit: '%' },
  pct_celular: { label: 'Con teléfono celular', icon: 'smartphone', unit: '%' },
  pct_autos: { label: 'Con automóvil', icon: 'car', unit: '%' },
  escolaridad: { label: 'Escolaridad promedio', icon: 'graduation-cap', unit: ' años' },
  pct_pea: { label: 'Participación económica', icon: 'chart-no-axes-column', unit: '%' },
  pct_ocupados: { label: 'Ocupación en la PEA', icon: 'briefcase-business', unit: '%' },
  pct_solteros: { label: 'Población soltera (12+)', icon: 'users', unit: '%' },
};

const integer = new Intl.NumberFormat('es-MX');
const decimal = new Intl.NumberFormat('es-MX', { maximumFractionDigits: 2 });
const collator = new Intl.Collator('es-MX', { numeric: true });
export const number = (value) => integer.format(value);
export const signed = (value) => (value > 0 ? '+' : '') + decimal.format(value);

export function format(key, value, difference = false) {
  if (!Number.isFinite(value)) return 'Sin dato';
  const unit = metrics[key].unit || '';
  const text = difference || key === 'cambio' ? signed(value) : decimal.format(value);
  return text + (difference && unit === '%' ? ' pp' : unit);
}

export function month(iso) {
  // Fechas de corte (no instantes): no desplazar el día al cambiar de zona horaria.
  const [year, index] = iso.split('-');
  return `${['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'][index - 1]} ${year}`;
}

export const normalize = (value) => value.toLowerCase().normalize('NFD').replace(/\p{M}/gu, '').trim();

export function label(row) {
  // El municipio 060 comparte su nombre con el estado vecino. El CSV conserva el nombre del ITER.
  const name = row.nombre_municipio === 'Quintana Roo' ? 'Quintana Roo, Yuc.' : row.nombre_municipio;
  return row.seccion_id ? `${name} · ${row.seccion_id}` : name;
}

export function matches(row, query) {
  const term = normalize(query);
  return normalize(label(row)).includes(term)
    || (row.seccion_id && /^#?\d+$/.test(term) && row.seccion === Number(term.replace('#', '')));
}

export function sorted(rows, key, ascending = false) {
  return [...rows].sort((a, b) => {
    const byName = collator.compare(label(a), label(b));
    if (key === 'nombre') return ascending ? byName : -byName;
    if (!Number.isFinite(a[key])) return Number.isFinite(b[key]) ? 1 : byName;
    if (!Number.isFinite(b[key])) return -1;
    return (ascending ? a[key] - b[key] : b[key] - a[key]) || byName;
  });
}

export function closestPeer(first, candidates, metric) {
  const housing = ['viviendas', 'pct_internet', 'pct_pc', 'pct_celular', 'pct_autos'];
  const base = housing.includes(metric) ? 'viviendas' : 'pobtot';
  const distance = (row) => Math.abs(row[base] - first[base]);
  return candidates.filter((row) => row.id !== first.id).sort((a, b) => distance(a) - distance(b))[0];
}

const sectorKeys = Object.keys(sectors);

function checkCounts(record) {
  // Solo se incorporan conteos al censo; un corte externo no puede sustituir nombres ni claves.
  if (!record || Object.keys(record).length !== sectorKeys.length + 1
      || !sectorKeys.every((k) => Number.isSafeInteger(record[k]) && record[k] >= 0)
      || !Number.isSafeInteger(record.total)
      || record.total !== sectorKeys.reduce((sum, k) => sum + record[k], 0)) {
    throw new Error('Conteos del DENUE inválidos');
  }
}

function checkRelease(snapshot, municipalities, sections) {
  checkCounts(snapshot?.estatal);
  if (!/^\d{4}-\d{2}-\d{2}$/.test(snapshot.fecha)
      || new Date(snapshot.fecha).toISOString().slice(0, 10) !== snapshot.fecha
      || snapshot.estatal.total < 100_000 || !Number.isInteger(snapshot.sin_seccion)
      || snapshot.sin_seccion < 0 || snapshot.sin_seccion > snapshot.estatal.total * 0.01) {
    throw new Error('Metadatos del DENUE inválidos');
  }
  for (const [level, layer] of [['municipios', municipalities], ['secciones', sections]]) {
    const totals = Object.fromEntries(sectorKeys.map((k) => [k, 0]));
    if (Object.keys(snapshot[level]).length !== layer.features.length) throw new Error('Cobertura incompleta');
    for (const { id } of layer.features) {
      const record = snapshot[level][id];
      checkCounts(record);
      for (const k of sectorKeys) totals[k] += record[k];
    }
    const missing = level === 'secciones' ? snapshot.sin_seccion : 0;
    if (sectorKeys.some((k) => totals[k] > snapshot.estatal[k])
        || sectorKeys.reduce((sum, k) => sum + totals[k], missing) !== snapshot.estatal.total) {
      throw new Error('Cobertura del DENUE inválida');
    }
  }
}

export function joinData(municipalities, sections, denue) {
  if (denue) {
    checkRelease(denue.actual, municipalities, sections);
    checkRelease(denue.anterior, municipalities, sections);
    if (denue.actual.fecha.slice(0, 7) <= denue.anterior.fecha.slice(0, 7)) throw new Error('Cortes no comparables');
  }
  function combine(props, current, previous) {
    if (!current) return props;
    return { ...props, ...current, previous, cambio: current.total - previous.total };
  }
  function rows(layer, level) {
    return layer.features.map(({ id, properties, geometry }) => ({
      id, geometry, ...combine(properties, denue?.actual[level][id], denue?.anterior[level][id]),
    }));
  }
  return {
    municipios: rows(municipalities, 'municipios'),
    secciones: rows(sections, 'secciones'),
    estado: combine(municipalities.estatal, denue?.actual.estatal, denue?.anterior.estatal),
    current: denue?.actual.fecha,
    previous: denue?.anterior.fecha,
    missing: denue?.actual.sin_seccion,
  };
}

const colors = ['#283d7c', '#2d59a7', '#1c83bb', '#09a9b1', '#26ceac', '#98f5b4'];

export function scaleFor(rows, key, level) {
  if (key === 'cambio') {
    return {
      labels: ['Disminuyó', 'Sin cambio', 'Aumentó'],
      colors: ['#e97580', '#415675', '#36dfad'],
      index: (v) => Math.sign(v) + 1,
    };
  }
  const values = rows.map((row) => row[key]).filter(Number.isFinite).sort((a, b) => a - b);
  // El total tiene una cola muy larga: sólo Mérida representa casi el 40 %.
  // Conservar umbrales comparables al cambiar de municipio y evitar intervalos vacíos.
  let cuts = key === 'total'
    ? (level === 'municipios' ? [200, 400, 800, 2000, 5000] : [1, 25, 75, 150, 300])
    : [1, 2, 3, 4, 5].map((n) => values[Math.floor(n * values.length / 6)]);
  cuts = [...new Set(cuts)].filter((v) => v > values[0] && v <= values.at(-1));
  const starts = [values[0] ?? 0, ...cuts];
  return {
    labels: starts.map((v, i) => decimal.format(v) + (i && i === cuts.length ? '+' : '')),
    colors: starts.map((_, i) => cuts.length ? colors[Math.round(i * (colors.length - 1) / cuts.length)] : colors[2]),
    index: (v) => cuts.filter((limit) => v >= limit).length,
  };
}

export function asCsv(rows, data) {
  const keys = Object.keys(metrics).filter((key) => data.current || !metrics[key].denue);
  const header = ['Municipio', 'Clave municipal', 'Sección', 'Censo'];
  if (data.current) header.push('Corte DENUE', 'Corte anterior', 'Establecimientos anteriores');
  header.push(...keys.map((key) => {
    const { label, unit } = metrics[key];
    return unit ? `${label} (${unit.trim()})` : label;
  }));
  const quote = (v) => `"${String(v ?? '').replaceAll('"', '""')}"`;
  const lines = [header, ...rows.map((row) => [
    row.nombre_municipio, row.municipio_id, row.seccion_id, 2020,
    ...(data.current ? [data.current, data.previous, row.previous.total] : []),
    ...keys.map((key) => row[key]),
  ])];
  return '\uFEFF' + lines.map((line) => line.map(quote).join(',')).join('\r\n');
}
