// Makes the 3D model and the picture of every Badge and Upgrade.
//   pnpm awards                      model them in Blender, compress them and record licences
//   pnpm awards badge-first-scan     the same for named ones only
//   pnpm awards --skip-blender       only the last steps
//   pnpm awards --quick              only small pictures, in .cache/awards/pictures, to check a shape
import { spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import {
  dedup,
  dequantize,
  meshopt,
  prune,
  simplify,
  textureCompress,
  weld,
} from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';
import sharp from 'sharp';
import { feature } from 'topojson-client';

const args = process.argv.slice(2);
const names = args.filter((a) => !a.startsWith('--'));
const quick = args.includes('--quick');
const cache = '.cache/awards';
const out = 'public/awards';
for (const d of [`${cache}/parts`, `${cache}/raw`, out]) mkdirSync(d, { recursive: true });
await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready, MeshoptSimplifier.ready]);
const io = new NodeIO()
  .registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });

/** Which of the game's own models each Badge shows. Their authors are credited with the Badge. */
const code = readFileSync('tools/awards/badges.py', 'utf8');
const uses = Object.fromEntries(
  code
    .split(/^@badge\('/m)
    .slice(1)
    .map((s) => [
      `badge-${s.slice(0, s.indexOf("'"))}`,
      [...new Set([...s.matchAll(/\bmodel\('([\w-]+)'/g)].map((m) => m[1]))],
    ]),
);

if (!args.includes('--skip-blender')) {
  await unpack();
  const r = spawnSync(
    'blender',
    [
      '-b',
      '--factory-startup',
      '-P',
      'tools/awards/make.py',
      '--',
      `${process.cwd()}/${cache}`,
      ...(quick ? ['--quick'] : []),
      ...names,
    ],
    { encoding: 'utf8', maxBuffer: 1e9 },
  );
  const failed = (r.stdout ?? '').split('\n').filter((l) => l.startsWith('FAIL'));
  if (r.error || r.status || failed.length)
    throw new Error(`${r.error?.message ?? failed.join('\n')}\n${r.stderr}`);
}
if (!quick) {
  await compress();
  record();
}

/** Blender cannot read the game's compressed files, so the parts that are used are written out plainly. */
async function unpack() {
  for (const name of new Set(Object.values(uses).flat())) {
    const file = `${cache}/parts/${name}.glb`;
    if (existsSync(file)) continue;
    const doc = await io.read(`public/models/${name}.lod0.glb`);
    await doc.transform(dequantize(), textureCompress({ encoder: sharp, targetFormat: 'png' }));
    for (const e of doc.getRoot().listExtensionsUsed())
      if (/meshopt|quantization|webp/.test(e.extensionName)) e.dispose();
    await io.write(file, doc);
  }
  const glove = await io.read('public/avatar/gloves-five.lod0.glb');
  await glove.transform(dequantize());
  const rig = JSON.parse(readFileSync('src/world/avatar/rig.json', 'utf8'));
  const node = glove
    .getRoot()
    .listNodes()
    .find((n) => n.getMesh());
  const [s, t] = [node.getWorldScale(), node.getWorldTranslation()];
  const pieces = node
    .getMesh()
    .listPrimitives()
    .map((p) => ({
      slot: p.getMaterial().getName().split(':')[0],
      position: Array.from(p.getAttribute('POSITION').getArray(), (v, i) => v * s[i % 3] + t[i % 3]),
      joints: [...p.getAttribute('JOINTS_0').getArray()],
      weights: [...p.getAttribute('WEIGHTS_0').getArray()],
      index: [...p.getIndices().getArray()],
    }));
  writeFileSync(
    `${cache}/parts/glove.json`,
    JSON.stringify({ bones: rig.bones, joints: rig.joints[0], pieces }),
  );
  // The land of the world, white on black, for the globe.
  const world = JSON.parse(readFileSync('node_modules/world-atlas/land-50m.json', 'utf8'));
  const [W, H] = [4096, 2048];
  const line = (ring) =>
    `M${ring.map(([x, y]) => `${(((x + 180) / 360) * W).toFixed(1)} ${(((90 - y) / 180) * H).toFixed(1)}`).join('L')}Z`;
  const land = feature(world, world.objects.land);
  const path = (land.features ?? [land])
    .flatMap((f) => (f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates))
    .flatMap((p) => p.map(line))
    .join('');
  await sharp(
    Buffer.from(
      `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}"><rect width="100%" height="100%"/><path d="${path}" fill="#fff" fill-rule="evenodd"/></svg>`,
    ),
  )
    .png()
    .toFile(`${cache}/parts/land.png`);
}

/** Two detail levels: the full one, and a light one for slow devices and for offline play. */
async function compress() {
  const LEVELS = [
    { triangles: 90000, error: 0.0015, texture: 2048, quality: 84 },
    { triangles: 9000, error: 0.03, texture: 512, quality: 78 },
  ];
  const count = (doc) =>
    doc
      .getRoot()
      .listMeshes()
      .flatMap((m) => m.listPrimitives())
      .reduce((n, p) => n + p.getIndices().getCount() / 3, 0);
  for (const f of readdirSync(`${cache}/raw`).filter((x) => x.endsWith('.glb'))) {
    const name = f.replace('.glb', '');
    if (names.length && !names.includes(name)) continue;
    const line = [];
    for (const [i, level] of LEVELS.entries()) {
      const doc = await io.read(`${cache}/raw/${f}`);
      await doc.transform(dedup(), weld());
      const ratio = level.triangles / count(doc);
      if (ratio < 1)
        await doc.transform(simplify({ simplifier: MeshoptSimplifier, ratio, error: level.error }));
      const pictures = { encoder: sharp, targetFormat: 'webp', resize: [level.texture, level.texture] };
      await doc.transform(
        textureCompress({ ...pictures, quality: level.quality, slots: /^(?!normal)/ }),
        textureCompress({ ...pictures, quality: level.quality + 4, slots: /^normal/ }),
        prune(),
        meshopt({ encoder: MeshoptEncoder, level: 'medium' }),
      );
      const file = `${out}/${name}.lod${i}.glb`;
      await io.write(file, doc);
      line.push(`${Math.round(count(doc))} triangles ${Math.round(statSync(file).size / 1024)} KB`);
    }
    const picture = `${out}/${name}.webp`;
    await sharp(`${cache}/pictures/${name}.png`)
      .resize(512)
      .webp({ quality: 86, alphaQuality: 90, smartSubsample: true })
      .toFile(picture);
    line.push(`picture ${Math.round(statSync(picture).size / 1024)} KB`);
    console.log(name, line.join(' | '));
  }
}

function record() {
  const all = JSON.parse(readFileSync('content/assets.json', 'utf8'));
  const assets = all.filter((a) => !a.file.startsWith('awards/'));
  const ui = JSON.parse(readFileSync('content/ui.json', 'utf8'));
  for (const f of readdirSync(out).sort()) {
    if (f.endsWith('.lod1.glb')) continue;
    const name = f.replace(/(\.lod0)?\.(glb|webp)$/, '');
    // Everything made by somebody else that can be seen in it.
    const from = (uses[name] ?? [])
      .map((m) => all.find((a) => a.file === `models/${m}.glb`))
      .filter((a) => a.licence !== 'project-made');
    const by = [...new Set(from.map((a) => a.author))];
    const licences = [...new Set(from.map((a) => a.licence))].filter((l) => l !== 'CC0');
    if (licences.length > 1) throw new Error(`${name} mixes the licences ${licences.join(' and ')}`);
    assets.push({
      file: `awards/${f.replace('.lod0', '')}`,
      title: `${name.startsWith('badge') ? 'Badge' : 'Upgrade'}: ${ui[name]}`,
      author: ['deepwonder', ...by].join(', '),
      licence: licences[0] ?? 'project-made',
      source: 'tools/awards',
      ...(from.length
        ? {
            changes: `Made for this project, with models that were posed, simplified and baked: ${from.map((a) => `“${a.title}” by ${a.author} (${a.licence}, ${a.source})`).join('; ')}`,
          }
        : {}),
    });
  }
  writeFileSync('content/assets.json', JSON.stringify(assets, null, 2) + '\n');
  const total = readdirSync(out).reduce((n, f) => n + statSync(`${out}/${f}`).size, 0);
  console.log(`${readdirSync(out).length} files ready, ${(total / 1e6).toFixed(1)} MB in all.`);
}
