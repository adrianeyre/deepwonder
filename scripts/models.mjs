// Turns source models into the files the game loads.
//   pnpm models              download, normalise in Blender, make detail levels, compress and record licences
//   pnpm models clownfish    the same for named models only
//   pnpm models --skip-blender   only the last steps
//   pnpm models <name> --no-record   leaves content/assets.json alone, while several people build at once
import { createHash } from 'node:crypto';
import { spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dedup, meshopt, prune, simplify, textureCompress, weld } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';
import sharp from 'sharp';

const args = process.argv.slice(2);
const names = args.filter((a) => !a.startsWith('--'));
const cache = '.cache/models';
const scans = JSON.parse(readFileSync('tools/models/scans.json', 'utf8'));
const sources = JSON.parse(readFileSync('tools/models/sources.json', 'utf8'));
const ALLOWED = ['CC0', 'CC BY 4.0', 'CC BY 3.0'];

/** High, Medium and Low: how many triangles to keep and the largest texture. */
const LEVELS = [
  { triangles: 26000, texture: 2048, quality: 82 },
  { triangles: 6500, texture: 1024, quality: 78 },
  { triangles: 1300, texture: 256, quality: 74 },
];
/** The smallest texture that a Creature may have on High. */
const CREATURE_TEXTURE = 2048;
const life = readdirSync('content/life').flatMap((f) =>
  JSON.parse(readFileSync(`content/life/${f}`, 'utf8')),
);
const creatures = new Set([
  ...readdirSync('content/creatures').map((f) => f.replace('.json', '')),
  ...life.filter((l) => l.kind === 'animal').map((l) => l.id),
]);
/** Corals, plants and other things in the lists of Supporting Life are lighter too, unless a list says "large". */
const things = new Set(life.filter((l) => l.kind === 'thing' && !l.large).map((l) => l.model ?? l.id));
/**
 * Some free models come with smaller textures. They are enlarged smoothly, and fine grain is added, so that
 * skin does not look smooth and blurred at Scan distance. The grain is the same every time.
 */
async function enlarge(texture, colour) {
  const size = CREATURE_TEXTURE;
  const { data, info } = await sharp(texture.getImage())
    .resize(size, size, { kernel: 'lanczos3', fit: 'fill' })
    .removeAlpha()
    .raw()
    .toBuffer({ resolveWithObject: true });
  let seed = 7;
  const random = () => (seed = (seed * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff;
  const noise = async (n) =>
    sharp(Buffer.from(Uint8Array.from({ length: n * n }, () => random() * 255)), {
      raw: { width: n, height: n, channels: 1 },
    })
      .resize(size, size, { kernel: 'cubic' })
      .extractChannel(0)
      .raw()
      .toBuffer();
  const [fine, coarse] = [await noise(1024), await noise(420)];
  const at = (x, y) => {
    const i = ((y + size) % size) * size + ((x + size) % size);
    return (fine[i] * 0.55 + coarse[i] * 0.45) / 255 - 0.5;
  };
  for (let y = 0; y < size; y++)
    for (let x = 0; x < size; x++) {
      const i = (y * size + x) * info.channels;
      if (colour)
        for (let c = 0; c < 3; c++) data[i + c] = Math.min(255, data[i + c] * (1 + at(x, y) * 0.16));
      else {
        data[i] = Math.max(0, Math.min(255, data[i] + (at(x + 1, y) - at(x - 1, y)) * 26));
        data[i + 1] = Math.max(0, Math.min(255, data[i + 1] + (at(x, y + 1) - at(x, y - 1)) * 26));
      }
    }
  texture
    .setImage(await sharp(data, { raw: info }).png({ compressionLevel: 1 }).toBuffer())
    .setMimeType('image/png');
}
/** Plants, rocks and litter appear in large numbers, so they are lighter. */
const SCENERY = [
  { triangles: 9000, texture: 1024, quality: 78 },
  { triangles: 2200, texture: 512, quality: 74 },
  { triangles: 450, texture: 128, quality: 70 },
];
/** A few shapes fall apart when the version for far away is as light as the others. Scans say so in scans.json. */
const LOW = { 'vampire-squid': { triangles: 3200, error: 0.012 } };
const isScenery = (n) =>
  /^(flora|rock|litter|coral(?!-trout|-bommie)|nodule|ice(?!fish|breaker|-cave)|mangrove|stalactite|vent-chimney|inoceramid)/.test(
    n,
  ) ||
  n === 'iceberg' ||
  things.has(n);

for (const [name, cfg] of Object.entries(scans)) {
  const s = sources[cfg.src];
  if (!s || !s.author || !s.source)
    throw new Error(`${name}: tools/models/sources.json needs a source, an author and a licence`);
  if (!ALLOWED.includes(s.licence))
    throw new Error(`${name}: the licence "${s.licence}" does not allow redistribution under ADR 0009`);
}

if (!args.includes('--skip-blender')) {
  mkdirSync(`${cache}/src`, { recursive: true });
  const wanted = Object.entries(scans).filter(([n]) => !names.length || names.includes(n));
  for (const [, cfg] of wanted) {
    const file = `${cache}/src/${cfg.src}.glb`;
    if (existsSync(file)) continue;
    console.log(`Downloading ${cfg.src}`);
    const body = Buffer.from(await (await fetch(sources[cfg.src].download)).arrayBuffer());
    const sum = createHash('sha256').update(body).digest('hex');
    if (sum !== sources[cfg.src].sha256) throw new Error(`${cfg.src}: the download has changed (${sum})`);
    writeFileSync(file, body);
  }
  const r = spawnSync(
    'blender',
    ['-b', '--factory-startup', '-P', 'tools/models/make.py', '--', `${process.cwd()}/${cache}`, ...names],
    { encoding: 'utf8', maxBuffer: 1e9 },
  );
  const failed = (r.stdout ?? '').split('\n').filter((l) => l.startsWith('FAIL'));
  for (const l of (r.stdout ?? '').split('\n')) if (l.startsWith('SKIP')) console.error(l);
  if (r.error || failed.length) throw new Error(r.error?.message ?? failed.join('\n'));
  // Blender reports success even when its script stops, and an older copy of the model must never be used by mistake.
  const made = new Set([...(r.stdout ?? '').matchAll(/^MADE (\S+)/gm)].map((m) => m[1]));
  const missing = names.length ? names.filter((n) => !made.has(n)) : made.size ? [] : ['every model'];
  if (missing.length)
    throw new Error(`Blender did not make ${missing.join(', ')}:\n${r.stderr.slice(-1500)}`);
}

await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready, MeshoptSimplifier.ready]);
const io = new NodeIO()
  .registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const count = (doc) =>
  doc
    .getRoot()
    .listMeshes()
    .flatMap((m) => m.listPrimitives())
    .reduce((n, p) => n + (p.getIndices()?.getCount() ?? p.getAttribute('POSITION').getCount()) / 3, 0);

mkdirSync('public/models', { recursive: true });
const all = readdirSync(`${cache}/normal`)
  // A name with a number, such as flora-fan.2, is a version that Blender made for further away.
  .filter((f) => !/\.\d\.glb$/.test(f))
  .map((f) => f.replace('.glb', ''))
  .filter((n) => !names.length || names.includes(n));
for (const name of all) {
  const line = [];
  for (const [i, level] of (isScenery(name) ? SCENERY : LEVELS).entries()) {
    const own = `${cache}/normal/${name}.${i}.glb`;
    const doc = await io.read(existsSync(own) ? own : `${cache}/normal/${name}.glb`);
    for (const m of doc.getRoot().listMeshes())
      for (const p of m.listPrimitives())
        for (const s of p.listSemantics())
          if (/^(COLOR|_(?!BONE$)|TANGENT|TEXCOORD_[1-9])/.test(s)) p.setAttribute(s, null);
    await doc.transform(dedup(), weld());
    const low = i === 2 ? (scans[name]?.low ?? LOW[name]) : undefined;
    const ratio = (low?.triangles ?? level.triangles) / count(doc);
    if (ratio < 1)
      await doc.transform(
        simplify({
          simplifier: MeshoptSimplifier,
          ratio,
          error: low?.error ?? (i === 0 ? 0.004 : i === 1 ? 0.02 : 0.08),
          lockBorder: false,
        }),
      );
    if (i === 0 && creatures.has(name)) {
      const done = new Set();
      for (const m of doc.getRoot().listMaterials())
        for (const [t, colour] of [
          [m.getBaseColorTexture(), true],
          [m.getNormalTexture(), false],
        ])
          if (t && !done.has(t) && Math.max(...t.getSize()) < CREATURE_TEXTURE) {
            done.add(t);
            await enlarge(t, colour);
          }
    }
    await doc.transform(
      textureCompress({
        encoder: sharp,
        targetFormat: 'webp',
        resize: [level.texture, level.texture],
        quality: level.quality,
        slots: /^(?!normal)/,
      }),
      textureCompress({
        encoder: sharp,
        targetFormat: 'webp',
        resize: [level.texture, level.texture],
        quality: level.quality - 8,
        slots: /^normal/,
      }),
      prune(),
      meshopt({ encoder: MeshoptEncoder, level: 'medium' }),
    );
    const file = `public/models/${name}.lod${i}.glb`;
    await io.write(file, doc);
    line.push(`${Math.round(count(doc))} triangles ${Math.round(statSync(file).size / 1024)} KB`);
  }
  const far = await io.read(`public/models/${name}.lod2.glb`);
  // The holes in a net of branches need some triangles too, so these may have more than other plants.
  if (existsSync(`${cache}/normal/${name}.2.glb`) && count(far) > 1200)
    throw new Error(
      `${name}: ${count(far)} triangles is too many for the version that is seen from far away`,
    );
  if (names.length) console.log(name, line.join(' | '));
}

if (args.includes('--no-record')) process.exit(0);
// A model is only recorded as made for this project when its shape is in our own scripts.
const scripts = [
  'species.py',
  'scenery.py',
  'sculpted.py',
  ...readdirSync('tools/models/life')
    .filter((f) => f.endsWith('.py'))
    .map((f) => `life/${f}`),
]
  .map((f) => readFileSync(`tools/models/${f}`, 'utf8'))
  .join('\n');
const listed = JSON.parse(readFileSync('content/assets.json', 'utf8'));
const old = new Map(listed.map((a) => [a.file, a]));
const entries = [];
for (const f of readdirSync('public/models')
  .filter((x) => x.endsWith('.lod0.glb'))
  .sort()) {
  const name = f.replace('.lod0.glb', '');
  const file = `models/${name}.glb`;
  const scan = scans[name];
  const s = scan && sources[scan.src];
  if (!s && !scripts.includes(`'${name}'`))
    throw new Error(
      `${name}: nobody knows where this model comes from. Add it to tools/models/scans.json, species.py or scenery.py`,
    );
  if (!s) {
    entries.push({
      file,
      title: name.replaceAll('-', ' '),
      author: 'deepwonder',
      licence: 'project-made',
      source: 'tools/models',
    });
    continue;
  }
  const changes = [
    'Reoriented',
    scan.unbend && 'straightened, reshaped to match fossils',
    scan.flippers && 'given longer flippers',
    (scan.dark || scan.dye || scan.recolour) && 'recoloured',
    'simplified, compressed and, where it had no texture, painted',
  ];
  entries.push({
    file,
    title: s.title,
    author: s.author,
    licence: s.licence,
    source: s.source,
    changes: changes.filter(Boolean).join(', '),
  });
}
// The models keep their place in the list, so that a change is easy to review.
const first = listed.findIndex((a) => a.file.startsWith('models/'));
const others = listed.filter((a) => !a.file.startsWith('models/'));
others.splice(first < 0 ? others.length : first, 0, ...entries);
writeFileSync('content/assets.json', JSON.stringify(others, null, 2) + '\n');
const changed = entries.filter((e) => JSON.stringify(e) !== JSON.stringify(old.get(e.file))).length;
console.log(`${all.length} models ready. ${changed} records of where a model comes from changed.`);
