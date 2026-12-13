// El visor distribuido funciona con un servidor estático, sin Node ni CDN.
import { copyFileSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';

const destination = 'public/vendor';
const icons = [
  'map', 'table-2', 'columns-2', 'download', 'search', 'arrow-up-right', 'arrow-down-right',
  'chevron-right', 'chevron-down', 'chevron-left', 'arrow-left', 'arrow-right', 'x',
  'map-pin', 'layers', 'plus', 'minus', 'maximize', 'minimize', 'locate-fixed',
  'users', 'store', 'wifi', 'database', 'info', 'refresh-cw', 'arrow-up', 'arrow-down',
  'arrow-up-down', 'chart-no-axes-column', 'list-ordered', 'building-2', 'graduation-cap',
  'house', 'smartphone', 'monitor', 'car', 'briefcase-business', 'trending-up', 'factory',
  'heart-pulse', 'utensils', 'check', 'filter', 'share-2',
];
mkdirSync(destination, { recursive: true });
for (const [name, file] of Object.entries({
  'leaflet.js': 'leaflet/dist/leaflet.js',
  'leaflet.css': 'leaflet/dist/leaflet.css',
  'leaflet-LICENSE.txt': 'leaflet/LICENSE',
  'dm-sans-LICENSE.txt': '@fontsource-variable/dm-sans/LICENSE',
  'lucide-LICENSE.txt': 'lucide-static/LICENSE',
})) {
  const content = readFileSync(`node_modules/${file}`, 'utf8')
    .replace(/\/\/# sourceMappingURL=.*/, '').replace(/[ \t]+\r?$/gm, '').replace(/\r/g, '');
  writeFileSync(`${destination}/${name}`, content.trimEnd() + '\n');
}
copyFileSync('node_modules/@fontsource-variable/dm-sans/files/dm-sans-latin-wght-normal.woff2',
  `${destination}/dm-sans.woff2`);
const symbols = icons.map((icon) => {
  const svg = readFileSync(`node_modules/lucide-static/icons/${icon}.svg`, 'utf8');
  const paths = svg.slice(svg.indexOf('>', svg.indexOf('<svg')) + 1, svg.indexOf('</svg>'));
  return `<symbol id="${icon}" viewBox="0 0 24 24">${paths}</symbol>`;
});
writeFileSync(`${destination}/icons.svg`, `<svg xmlns="http://www.w3.org/2000/svg">
${symbols.join('\n')}
</svg>\n`);
