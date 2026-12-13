import { readFileSync } from 'node:fs';
import test from 'node:test';
import assert from 'node:assert/strict';
import { asCsv, closestPeer, format, joinData, label, matches, scaleFor, sorted } from '../public/model.js';

const read = (name) => JSON.parse(readFileSync(`public/data/${name}.json`));
const municipal = read('municipios');
const sections = read('yucatan_viral');
const releases = read('denue');
const data = joinData(municipal, sections, releases);

test('El atlas distingue Censo 2020 y DENUE sin perder cobertura', () => {
  assert.equal(data.municipios.length, 106);
  assert.equal(data.secciones.length, 1122);
  assert.equal(data.estado.cambio, releases.actual.estatal.total - releases.anterior.estatal.total);
  assert.equal(data.municipios.find((r) => r.id === '050').pct_internet, 71.55);
  const census = joinData(municipal, sections, null);
  assert.equal(census.estado.pobtot, 2320898);
  assert.equal(census.estado.total, undefined);
  assert.doesNotMatch(asCsv(census.municipios, census), /DENUE|undefined/);
});

test('Rechaza cortes incompletos, fechas inválidas, campos ajenos y sectores que no cuadran', () => {
  for (const change of [
    (s) => { delete s.secciones['0254']; },
    (s) => { s.fecha = '2027-02-30'; },
    (s) => { s.municipios['050'].nombre_municipio = 'Otro'; },
    (s) => { s.estatal.comercio++; s.estatal.otros--; },
    (s) => { s.sin_seccion++; },
  ]) {
    const bad = structuredClone(releases);
    change(bad.actual);
    assert.throws(() => joinData(municipal, sections, bad));
  }
  assert.throws(() => joinData(municipal, sections, { actual: releases.anterior, anterior: releases.actual }));
});

test('Búsqueda insensible a acentos y claves con ceros iniciales', () => {
  const section = data.secciones.find((r) => r.id === '0254');
  assert.ok(matches(section, '  MERIDA '));
  assert.ok(matches(section, '0254'));
  assert.ok(matches(section, '#254'));
  assert.ok(!matches(section, 'Valladolid'));
  const quintanaRoo = data.secciones.find((r) => r.id === '0765');
  assert.equal(quintanaRoo.municipio_id, '060');
  assert.equal(label(quintanaRoo), 'Quintana Roo, Yuc. · 0765');
  assert.ok(asCsv([quintanaRoo], data).includes('"Quintana Roo","060","0765"'));
});

test('La sugerencia del comparador se basa en viviendas o habitantes, no en el valor máximo', () => {
  const a = { id: 'a', pobtot: 1000, viviendas: 300 };
  const b = { id: 'b', pobtot: 1010, viviendas: 451 };
  const c = { id: 'c', pobtot: 1200, viviendas: 305 };
  assert.equal(closestPeer(a, [a, b, c], 'pct_internet'), c);
  assert.equal(closestPeer(a, [a, b, c], 'total'), b);
});

test('Los ceros y los cambios negativos se ordenan y pintan, las ausencias no', () => {
  const rows = [{ cambio: 0 }, { cambio: null }, { cambio: 1 }, { cambio: -1 }];
  assert.deepEqual(sorted(rows, 'cambio', true).map((r) => r.cambio), [-1, 0, 1, null]);
  assert.deepEqual(sorted(rows, 'cambio').map((r) => r.cambio), [1, 0, -1, null]);
  assert.equal(format('pct_pc', 0), '0%');
  assert.equal(format('pct_pc', null), 'Sin dato');
  assert.equal(format('pct_pc', -5, true), '-5 pp');
  const same = scaleFor([{ total: 0 }, { total: 0 }], 'total', 'secciones');
  assert.equal(same.colors.length, 1);
  assert.equal(same.index(0), 0);
  const scale = scaleFor(data.municipios, 'total', 'municipios');
  assert.equal(scale.index(199), 0);
  assert.equal(scale.index(200), 1);
  assert.equal(scale.index(56948), scale.colors.length - 1);
});

test('El CSV conserva el filtro, las claves y ambas fechas', () => {
  const output = asCsv(data.secciones.filter((r) => r.id === '0254'), data);
  assert.ok(output.startsWith('\uFEFF'));
  assert.equal(output.split('\r\n').length, 2);
  assert.ok(output.includes(`"Mérida","050","0254","2020","${data.current}","${data.previous}"`));
});
