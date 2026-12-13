import { readFileSync } from 'node:fs';
import { test, expect } from '@playwright/test';
import { month, number } from '../public/model.js';

const releases = JSON.parse(readFileSync('public/data/denue.json'));
const total = number(releases.actual.estatal.total);

function nextEdition() {
  const next = structuredClone(releases);
  next.anterior = releases.actual;
  next.actual.fecha = `${Number(releases.actual.fecha.slice(0, 4)) + 1}-05-20`;
  return next;
}

test.beforeEach(async ({ page }) => {
  page.on('pageerror', (error) => { throw error; });
  // La navegación y los cálculos no dependen de las teselas de calle.
  await page.route('https://tile.openstreetmap.org/**', (route) => route.abort());
});

test('Mapa estatal y ranking', async ({ page }) => {
  await page.goto('/');
  await expect(page.locator('#loading')).toBeHidden();
  await expect(page.locator('h1')).toHaveText('Yucatán');
  await expect(page.locator('.primary-stat strong')).toHaveText(total);
  await expect(page.locator('.ranking button')).toHaveCount(5);
  await expect(page.locator('.capital')).toBeVisible();
  await expect(page.locator('#legend .scale i')).toHaveCount(6);
  await expect(page.locator('#map canvas').first()).toBeVisible();
});

test('Del polígono de Mérida a las secciones y al comparador', async ({ page }) => {
  await page.goto('/');
  const city = page.locator('.capital');
  await expect(city).toBeVisible();
  const rect = await city.boundingBox();
  await page.mouse.click(rect.x + 4, rect.y + rect.height / 2);
  await expect(page.locator('h1')).toHaveText('Mérida');
  await expect(page.locator('#summary')).toContainText('473 secciones');
  await page.locator('[data-drill]').click();
  await expect(page.locator('[data-level="secciones"]')).toHaveAttribute('aria-pressed', 'true');
  await page.locator('#compare').click();
  await expect(page.locator('#compare-title')).toHaveText('Comparar secciones');
  await page.locator('#first').selectOption('0254');
  await page.locator('#second').selectOption('0258');
  await expect(page.locator('#comparison-rows')).toContainText('17,022');
  await expect(page.locator('#comparison-rows')).toContainText('90.34%');
  await page.keyboard.press('Escape');
  await expect(page.locator('#comparison')).toBeHidden();
});

test('Buscador por teclado, nueva capa, orden y enlace reproducible', async ({ page }) => {
  await page.goto('/');
  await page.locator('#search').fill('merida');
  await page.locator('#search').press('Enter');
  await expect(page.locator('h1')).toHaveText('Mérida');
  await page.locator('#layer').click();
  await page.locator('#choices [data-key="pct_internet"]').click();
  await expect(page.locator('.primary-stat strong')).toHaveText('71.55%');
  await expect(page.locator('#legend')).toContainText('Viviendas con internet');
  await page.locator('[data-back]').click();
  await page.locator('[data-level="secciones"]').click();
  await page.locator('[data-rank]').click();
  await expect(page.locator('.ranking button').first()).toContainText('0%');
  await page.locator('#search').fill('254');
  await page.locator('#search').press('Enter');
  await page.reload();
  await expect(page.locator('h1')).toHaveText('Sección 0254');
  await expect(page.locator('.primary-stat strong')).toHaveText('90.34%');
});

test('Un municipio con una sola sección aún permite elegir otra zona para comparar', async ({ page }) => {
  await page.goto('/#nivel=secciones&zona=0765');
  await expect(page.locator('#summary')).toContainText('Quintana Roo · Yucatán');
  await page.locator('#compare').click();
  await expect(page.locator('#first option:checked')).toHaveText('Quintana Roo, Yuc. · 0765');
  await expect(page.locator('#second')).not.toHaveValue('0765');
  await expect(page.locator('#comparison-rows')).toContainText('976');
});

test('Tabla filtrada, descarga CSV y vuelta al mapa', async ({ page }) => {
  await page.goto('/');
  await page.locator('#show-table').click();
  await expect(page.locator('#rows tr')).toHaveCount(106);
  await page.locator('#filter').fill('zzz');
  await expect(page.locator('#empty')).toBeVisible();
  await expect(page.locator('#download')).toBeDisabled();
  await page.locator('#filter').fill('tizimin');
  await expect(page.locator('#rows tr')).toHaveCount(1);
  await page.locator('[data-sort="pobtot"]').click();
  const waiting = page.waitForEvent('download');
  await page.locator('#download').click();
  const csv = readFileSync(await (await waiting).path(), 'utf8');
  expect(csv.split('\r\n')).toHaveLength(2);
  expect(csv).toContain('"Tizimín","096"');
  await page.locator('#rows button').first().click();
  await expect(page.locator('h1')).toHaveText('Tizimín');
  await expect(page.locator('#map')).toBeVisible();
});

test('Se actualiza sin recargar ni perder la zona; un error conserva el corte', async ({ page }) => {
  await page.clock.install();
  await page.goto('/#zona=050');
  await expect(page.locator('h1')).toHaveText('Mérida');
  const next = nextEdition();
  await page.route('**/data/denue.json', (route) => route.fulfill({ json: next }));
  await page.clock.fastForward(30 * 60 * 1000 + 1);
  await expect(page.locator('#edition')).toContainText(month(next.actual.fecha));
  await expect(page.locator('h1')).toHaveText('Mérida');
  await page.route('**/data/denue.json', (route) => route.fulfill({ status: 503 }));
  await page.locator('.status').click();
  await page.locator('#refresh').click();
  await expect(page.locator('#refresh-result')).toContainText('Se conservan');
  await expect(page.locator('#edition')).toContainText(month(next.actual.fecha));
});

test('Una copia estática HTTPS recibe el corte de main sin redesplegar y nunca retrocede', async ({ page }) => {
  // Simular un sitio publicado con la copia del repositorio como origen independiente.
  await page.route('https://atlas.test/**', async (route) => {
    const response = await page.request.get(new URL(route.request().url()).pathname);
    await route.fulfill({ response });
  });
  let remote = nextEdition();
  await page.route('https://raw.githubusercontent.com/David2903/yucatan/main/public/data/denue.json',
    (route) => route.fulfill({ json: remote, headers: { 'Access-Control-Allow-Origin': '*' } }));
  await page.goto('https://atlas.test/#indicador=cambio');
  const current = month(remote.actual.fecha);
  await expect(page.locator('#edition')).toContainText(current);
  await expect(page.locator('.primary-stat strong')).toHaveText('0');
  remote = releases;
  await page.locator('.status').click();
  await page.locator('#refresh').click();
  await expect(page.locator('#refresh-result')).toContainText('Se conservan');
  await expect(page.locator('#edition')).toContainText(current);
});

test('Detecta correcciones con la misma fecha y no reinicia la tabla sin cambios', async ({ page }) => {
  await page.goto('/#vista=tabla');
  await expect(page.locator('#rows tr')).toHaveCount(106);
  const table = page.locator('.table-scroll');
  await table.evaluate((el) => { el.scrollTop = 400; });
  await page.locator('.status').click();
  await page.locator('#refresh').click();
  await expect(page.locator('#refresh-result')).toContainText('la misma');
  expect(await table.evaluate((el) => el.scrollTop)).toBe(400);
  const { actual, anterior } = structuredClone(releases);
  for (const row of [actual.estatal, actual.municipios['050'], actual.secciones['0254']]) {
    row.total++;
    row.comercio++;
  }
  await page.route('**/data/denue.json', (route) => route.fulfill({ json: { actual, anterior } }));
  await page.locator('#refresh').click();
  await expect(page.locator('#refresh-result')).toContainText('actualizado');
  await expect(page.locator('.primary-stat strong')).toHaveText(number(actual.estatal.total));
});

test('Ante un directorio ausente el censo sigue disponible', async ({ page }) => {
  await page.route('**/data/denue.json', (route) => route.abort());
  await page.goto('/');
  await expect(page.locator('#edition')).toHaveText('Solo Censo 2020');
  await expect(page.locator('.primary-stat strong')).toHaveText('2,320,898');
  await page.locator('#layer').click();
  await expect(page.locator('#choices [data-key="total"]')).toHaveCount(0);
  await page.route('**/data/denue.json', (route) => route.fulfill({ json: releases }));
  await page.locator('.status').click();
  await page.locator('#refresh').click();
  await expect(page.locator('#edition')).toContainText(month(releases.actual.fecha));
  await expect(page.locator('#choices [data-key="total"]')).toHaveCount(1);
});

test('Portátil: el ranking y el acceso a la tabla quedan a la vista', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 720 });
  await page.goto('/');
  await expect(page.locator('.ranking')).toBeInViewport({ ratio: 1 });
  await expect(page.locator('[data-table]')).toBeInViewport({ ratio: 1 });
});

test.describe('Móvil', () => {
  test.use({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });

  test('Mapa estatal sin desborde y capas accesibles', async ({ page }) => {
    await page.goto('/');
    await expect(page.locator('h1')).toHaveText('Yucatán');
    expect(await page.evaluate(() => document.body.scrollWidth)).toBe(390);
    await page.locator('#layer').tap();
    await page.locator('#choices [data-key="pct_internet"]').tap();
    await expect(page.locator('#legend')).toContainText('Viviendas con internet');
    await page.locator('#search').fill('merida');
    await page.locator('#result-0').tap();
    await expect(page.locator('h1')).toHaveText('Mérida');
    await expect(page.locator('#legend .scale')).toBeHidden();
    await page.locator('.legend-title').tap();
    await expect(page.locator('#legend .scale')).toBeVisible();
    await page.locator('.legend-title').tap();
    await page.locator('#home').tap();
    await expect(page.locator('#legend .scale')).toBeVisible();
    await expect(page.locator('#summary')).toContainText('51.63%');
  });

  test('Comparar el indicador elegido y salir de la tabla de un municipio', async ({ page }) => {
    await page.goto('/#nivel=secciones&zona=0254&vista=tabla&indicador=pct_internet');
    await expect(page.locator('#rows tr')).toHaveCount(473);
    await page.locator('#compare').tap();
    await expect(page.locator('#second')).toHaveValue('0643');
    const first = page.locator('#comparison-rows tbody tr').first();
    await expect(first).toContainText('Viviendas con internet');
    await expect(first).toContainText('90.34%');
    await expect(first).toContainText('pp');
    await page.evaluate(() => document.fonts.ready);
    const overflow = await page.locator('#comparison-rows :is(th, td)').evaluateAll((cells) =>
      cells.filter((cell) => cell.scrollWidth > cell.clientWidth + 1).map((cell) => cell.textContent));
    expect(overflow).toEqual([]);
    await page.locator('#comparison [data-close]').tap();
    await page.locator('#all-sections').tap();
    await expect(page.locator('#rows tr')).toHaveCount(1122);
    await expect(page.locator('#table-title')).toHaveText('Yucatán');
    await expect(page.locator('#all-sections')).toBeHidden();
  });
});

test('El componente de Streamlit sirve el mismo atlas', async ({ page }) => {
  test.skip(process.env.ATLAS_STREAMLIT !== '1', 'Usa ATLAS_STREAMLIT=1 para probar también el servidor Python.');
  await page.goto('http://127.0.0.1:8501/');
  const frame = page.frameLocator('iframe[title$="atlas_yucatan"]');
  await expect(frame.locator('.primary-stat strong')).toHaveText(total, { timeout: 15000 });
  await expect(frame.locator('.capital')).toBeVisible();
  const rect = await page.locator('iframe[title$="atlas_yucatan"]').boundingBox();
  expect(rect.height).toBeGreaterThan(860);
});
