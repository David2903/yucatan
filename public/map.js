import { format, label, metrics, scaleFor } from './model.js';

const L = window.L;
const STREET_ZOOM = 10.5;
const places = [
  [21.69, -89.7, 'Golfo de México', 'sea'],
  [19.67, -90.03, 'Campeche', 'region'],
  [19.98, -87.91, 'Quintana Roo', 'region'],
  [21.16, -86.85, 'Cancún', 'neighbor'],
  [20.63, -87.08, 'Playa del Carmen', 'neighbor'],
  [20.21, -87.46, 'Tulum', 'neighbor'],
  [19.58, -88.04, 'Felipe Carrillo Puerto', 'neighbor'],
  [19.85, -90.53, 'S. F. de Campeche', 'neighbor'],
];

// Nombres anclados en las cabeceras del ITER, no en el centro del polígono.
function drawLabels(map, layer, cities) {
  layer.clearLayers();
  const { x: width, y: height } = map.getSize();
  const zoom = map.getZoom();
  const small = matchMedia('(max-width: 760px)').matches;
  const used = [];
  function add(lat, lon, name, type) {
    const p = map.latLngToContainerPoint([lat, lon]);
    const center = ['sea', 'region'].includes(type);
    const w = name.length * (center ? 11 : small ? 5.8 : 7.4) + (type === 'capital' ? 30 : 16);
    const x = center ? p.x - w / 2 : p.x;
    if (x < 2 || x + w > width - 4 || p.y < 18 || p.y > height - 22) return;
    if (used.some((a) => Math.abs(p.y - a.y) < (small ? 22 : 32) && x < a.end && x + w + 14 > a.x)) return;
    used.push({ x, y: p.y, end: x + w + 14 });
    const text = document.createElement('span');
    text.textContent = name;
    text.className = type;
    L.marker([lat, lon], {
      icon: L.divIcon({ className: 'place', html: text, iconSize: [0, 0] }),
      interactive: false, keyboard: false,
    }).addTo(layer);
  }
  if (zoom < STREET_ZOOM) {
    const count = zoom > 9.4 ? cities.length : width < 600 ? 6 : zoom < 8 ? 10 : 17;
    for (const city of cities.slice(0, count)) {
      add(city.lat, city.lon, label(city), city.id === '050' ? 'capital' : 'city');
    }
    if (width >= 600) places.forEach((place) => add(...place));
  }
}

function background(map, context) {
  map.createPane('land').style.zIndex = '210';
  map.createPane('streets').style.zIndex = '245';
  const styles = {
    tierra: { fillColor: '#1b2a38', fillOpacity: 1, color: '#394b5e', weight: 1 },
    limites: { color: '#65778a', opacity: 0.6, weight: 1.2, dashArray: '5 5' },
    caminos: { color: '#536578', opacity: 0.5, weight: 1 },
  };
  L.geoJSON(context, {
    pane: 'land', interactive: false, style: (f) => styles[f.properties.tipo],
  }).addTo(map);
  const grid = { pane: 'land', interactive: false, color: '#9bcde5', weight: 0.6, opacity: 0.08 };
  for (let lat = 17; lat <= 25; lat += 0.5) L.polyline([[lat, -95], [lat, -83]], grid).addTo(map);
  for (let lon = -95; lon <= -83; lon += 0.5) L.polyline([[17, lon], [25, lon]], grid).addTo(map);

  // Calles opcionales al acercarse. El mapa estatal y los datos son locales.
  L.control.attribution({ prefix: false }).addAttribution('INE · INEGI · Natural Earth').addTo(map);
  const streets = L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    pane: 'streets', minZoom: 11, maxZoom: 18, keepBuffer: 1, updateWhenIdle: true,
    attribution: '© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a>',
  });
  map.on('zoomend', () => {
    if (map.getZoom() >= STREET_ZOOM) streets.addTo(map);
    else streets.remove();
  });
  L.control.scale({ imperial: false, position: 'bottomright', maxWidth: 90 }).addTo(map);
}

export function createMap(context, municipalities, onPick) {
  const map = L.map('map', {
    center: [20.58, -88.89], zoom: 8,
    zoomControl: false, attributionControl: false, preferCanvas: true,
    minZoom: 6, maxZoom: 18, zoomSnap: 0.05, zoomDelta: 0.75, wheelPxPerZoomLevel: 110,
    maxBounds: [[18.1, -92.3], [23, -85.6]], maxBoundsViscosity: 0.85,
  });
  background(map, context);
  const labels = L.layerGroup().addTo(map);
  const priority = ['050', '102', '096', '059', '040', '079', '011', '089', '061', '052',
    '058', '048', '032', '069', '006', '019', '053'];
  const cities = [...municipalities].sort((a, b) =>
    (priority.indexOf(a.id) + 1 || 200) - (priority.indexOf(b.id) + 1 || 200) || b.pobtot - a.pobtot);
  let polygons, key, scale, selected;
  const byId = new Map();
  const legend = document.querySelector('#legend');
  const mobile = matchMedia('(max-width: 760px)');
  let compact = false;

  function adjustLegend() {
    const detail = mobile.matches && (Boolean(selected) || map.getZoom() > 8);
    // Respetar la elección manual hasta cambiar entre vista general y de detalle.
    if (detail !== compact) legend.open = !detail;
    compact = detail;
  }

  function style(feature) {
    const value = feature.properties[key];
    const active = selected === feature.properties.id;
    const close = map.getZoom() >= STREET_ZOOM;
    return {
      fillColor: Number.isFinite(value) ? scale.colors[scale.index(value)] : '#596576',
      fillOpacity: close ? (map.getZoom() > 13 ? 0.34 : 0.52) : 0.95,
      color: active ? '#ffffff' : '#b7dbed',
      weight: active ? 2.8 : (feature.properties.seccion_id && map.getZoom() < 9 ? 0.45 : 0.95),
      opacity: active ? 1 : 0.63,
    };
  }

  function bind(feature, layer) {
    const row = feature.properties;
    byId.set(row.id, layer);
    layer.on('click', () => {
      layer.closeTooltip();
      onPick(row);
    });
    if (matchMedia('(hover: hover)').matches) {
      layer.on('mouseover', () => layer.setStyle({ color: '#fff', weight: 2, opacity: 1 }).bringToFront());
      layer.on('mouseout', () => layer.setStyle(style(feature)));
      layer.bindTooltip(() => {
        const tooltip = document.createElement('div');
        const title = document.createElement('strong');
        title.textContent = label(row);
        const value = document.createElement('b');
        value.textContent = format(key, row[key]);
        tooltip.append(title, metrics[key].label, value);
        return tooltip;
      }, { className: 'map-tooltip', sticky: true, opacity: 1, offset: [12, 0] });
    }
  }

  function fit() {
    if (!polygons || !map.getContainer().offsetWidth) return;
    const target = byId.get(selected) || polygons;
    const { x, y } = map.getSize();
    const side = Math.round(x * (selected ? 0.16 : 0.05));
    map.fitBounds(target.getBounds(), {
      paddingTopLeft: [side, Math.min(82, Math.round(y * 0.16))],
      paddingBottomRight: [side, mobile.matches ? 90 : Math.min(104, Math.round(y * 0.2))],
      maxZoom: selected ? 15 : 12, animate: false,
    });
    adjustLegend();
  }

  function draw(rows, metric, level, focus, recenter) {
    key = metric;
    selected = focus;
    scale = scaleFor(rows, key, level);
    polygons?.remove();
    byId.clear();
    polygons = L.geoJSON(rows.map((row) => ({
      type: 'Feature', geometry: row.geometry, properties: row,
    })), { style, onEachFeature: bind, smoothFactor: 0.4, bubblingMouseEvents: false }).addTo(map);
    byId.get(selected)?.bringToFront();
    legend.querySelector('.legend-name').textContent = metrics[key].label;
    legend.querySelector('.legend-unit').textContent = metrics[key].unit?.trim() || '';
    legend.querySelector('.scale').innerHTML = scale.labels.map((text, i) =>
      `<div><i style="background:${scale.colors[i]}"></i>${text}</div>`).join('');
    if (recenter) fit();
  }

  map.on('moveend', () => drawLabels(map, labels, cities));
  map.on('zoomend', () => {
    polygons?.setStyle(style);
    adjustLegend();
  });
  new ResizeObserver(() => {
    if (map.getContainer().offsetWidth) {
      map.invalidateSize({ animate: false });
      fit();
    }
  }).observe(map.getContainer());
  document.querySelector('#zoom-in').onclick = () => map.zoomIn();
  document.querySelector('#zoom-out').onclick = () => map.zoomOut();
  document.querySelector('#center').onclick = fit;
  return { draw, fit };
}
