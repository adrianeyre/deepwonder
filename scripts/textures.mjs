// Downloads the CC0 surface textures from Poly Haven and converts them. Run once with "node scripts/textures.mjs".
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import sharp from 'sharp';

const LIST = {
  sand: ['coast_sand_01', 'Rob Tuytel'],
  rubble: ['coral_gravel', 'Rob Tuytel'],
  rock: ['aerial_rocks_02', 'Rob Tuytel'],
  mud: ['brown_mud', 'Rob Tuytel'],
  snow: ['snow_02', 'Rob Tuytel'],
  planks: ['brown_planks_05', 'Rob Tuytel'],
};
mkdirSync('public/textures', { recursive: true });
const get = async (u) => (await fetch(u, { headers: { 'User-Agent': 'asset-fetch/1.0' } })).arrayBuffer();
const assets = JSON.parse(readFileSync('content/assets.json', 'utf8')).filter(
  (a) => !a.file.startsWith('textures/'),
);
for (const [name, [id, author]] of Object.entries(LIST)) {
  const files = JSON.parse(Buffer.from(await get(`https://api.polyhaven.com/files/${id}`)).toString());
  for (const [kind, key] of [
    ['c', 'Diffuse'],
    ['n', 'nor_gl'],
  ]) {
    const img = Buffer.from(await get(files[key]['1k'].jpg.url));
    writeFileSync(
      `public/textures/${name}-${kind}.webp`,
      await sharp(img)
        .resize(1024)
        .webp({ quality: kind === 'c' ? 78 : 72 })
        .toBuffer(),
    );
    assets.push({
      file: `textures/${name}-${kind}.webp`,
      title: id,
      author,
      licence: 'CC0',
      source: `https://polyhaven.com/a/${id}`,
      changes: 'Converted to WebP',
    });
  }
}
writeFileSync('content/assets.json', JSON.stringify(assets, null, 2) + '\n');
