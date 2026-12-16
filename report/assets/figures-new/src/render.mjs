import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { Resvg } from '@resvg/resvg-js';

const here = path.dirname(fileURLToPath(import.meta.url));
const outDir = path.resolve(here, '..');
const builders = {
  'metal-stack': ['metal-stack.mjs', 'buildMetalStack'],
  'metal-stack-clean': ['metal-stack.mjs', 'buildMetalStackClean'],
  'antenna-effect': ['antenna-effect.mjs', 'buildAntennaEffect'],
  'antenna-effect-clean': ['antenna-effect.mjs', 'buildAntennaEffectClean'],
  'std-cell-routing': ['std-cell-routing.mjs', 'buildStdCellRouting'],
  'std-cell-routing-clean': ['std-cell-routing.mjs', 'buildStdCellRoutingClean'],
  'hero-two-dies': ['hero-two-dies.mjs', 'buildHeroTwoDies'],
  'cover-art': ['cover-art.mjs', 'buildCoverArt'],
};
const customFit = {
  'cover-art': { mode: 'height', value: 3508 }, // A4 at 300 dpi: 2480 x 3508
};
const fontFiles = [
  'C:/Windows/Fonts/HarmonyOS_Sans_SC_Regular.ttf',
  'C:/Windows/Fonts/HarmonyOS_Sans_SC_Bold.ttf',
  'C:/Windows/Fonts/segoeui.ttf',
  'C:/Windows/Fonts/seguisb.ttf',
  'C:/Windows/Fonts/segoeuib.ttf',
  'C:/Windows/Fonts/consola.ttf',
  'C:/Windows/Fonts/consolab.ttf',
  'C:/Windows/Fonts/msyh.ttc',
  'C:/Windows/Fonts/msyhbd.ttc',
];
const args = process.argv.slice(2);
const names = args.length ? args : Object.keys(builders);
for (const name of names) {
  const [file, fn] = builders[name] || [];
  if (!file) throw new Error('Unknown figure: ' + name);
  const mod = await import('./' + file);
  const svg = mod[fn]();
  const svgPath = path.join(outDir, name + '.svg');
  const pngPath = path.join(outDir, name + '.png');
  fs.writeFileSync(svgPath, svg);
  const resvg = new Resvg(svg, {
    fitTo: customFit[name] || { mode: 'width', value: 3600 },
    font: { loadSystemFonts: true, defaultFontFamily: 'HarmonyOS Sans SC', fontFiles },
  });
  const png = resvg.render();
  fs.writeFileSync(pngPath, png.asPng());
  console.log(name, png.width + 'x' + png.height, '| svg', (svg.length / 1024).toFixed(1) + ' KB', '| png', (fs.statSync(pngPath).size / 1024).toFixed(0) + ' KB');
}
