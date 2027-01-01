// Turns the Avatar's source models into the files the game loads. ADR 0023 explains how the parts fit together.
//   pnpm avatar                 download, model in Blender, make detail levels and textures, and record licences
//   pnpm avatar --skip-blender  only the last steps
//   pnpm avatar suit-full       the same for named parts only
import { createHash } from 'node:crypto';
import { spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs';
import { Document, Logger, NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { meshopt } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';
import sharp from 'sharp';

const args = process.argv.slice(2);
const names = args.filter((a) => !a.startsWith('--'));
const cache = '.cache/avatar';
const packs = `${cache}/packs`;
const out = 'public/avatar';
const sources = JSON.parse(readFileSync('tools/avatar/sources.json', 'utf8'));
for (const d of [`${cache}/zips`, `${cache}/raw`, `${cache}/masters`, packs, out])
  mkdirSync(d, { recursive: true });

if (!args.includes('--skip-blender')) {
  for (const [name, s] of Object.entries(sources.packs)) {
    if (existsSync(`${packs}/${name}`)) continue;
    console.log(`Downloading ${name}`);
    const body = Buffer.from(await (await fetch(s.download)).arrayBuffer());
    const sum = createHash('sha256').update(body).digest('hex');
    // The body model comes from a code repository, whose archive changes when anything in it does.
    if (s.sha256 && sum !== s.sha256) throw new Error(`${name}: the download has changed (${sum})`);
    writeFileSync(`${cache}/zips/${name}.zip`, body);
    const r = spawnSync('unzip', ['-q', '-n', `${cache}/zips/${name}.zip`, '-d', `${packs}/${name}`]);
    if (r.status) throw new Error(`${name}: could not be unpacked`);
  }
  for (const [script, folder] of [
    ['export', 'raw'],
    ['fabric', 'masters'],
  ]) {
    const r = spawnSync(
      'blender',
      [
        '-b',
        '--factory-startup',
        '-P',
        `tools/avatar/${script}.py`,
        '--',
        `${process.cwd()}/${cache}/${folder}`,
        ...(script === 'export' ? names : []),
      ],
      { encoding: 'utf8', maxBuffer: 1e9 },
    );
    const failed = (r.stdout ?? '').split('\n').filter((l) => l.startsWith('FAIL'));
    if (r.error || r.status || failed.length)
      throw new Error(r.error?.message ?? (failed.join('\n') || r.stderr));
  }
}

await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready, MeshoptSimplifier.ready]);
const io = new NodeIO()
  .registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });

/** High, Medium and Low: how many triangles to keep. */
const triangles = (name) =>
  /^(suit|jacket)-/.test(name)
    ? [30000, 8000, 2200]
    : name.startsWith('hair-')
      ? [16000, 8000, 4000]
      : name === 'skin-head'
        ? [9000, 4000, 1400]
        : /^(chair|cover|tank|trousers)/.test(name)
          ? [14000, 5000, 1500]
          : [9000, 3200, 900];
/** A body or face that moves a part by less than this is left out. */
const SMALL = 0.0003;

/** Reads every slot of a part into one list, so that joins between slots are simplified together and never open. */
function gather(doc) {
  const mesh = doc.getRoot().listMeshes()[0];
  const prims = mesh.listPrimitives();
  const total = prims.reduce((n, p) => n + p.getAttribute('POSITION').getCount(), 0);
  const morphs = mesh.getExtras().targetNames ?? [];
  const all = {
    position: new Float32Array(total * 3),
    normal: new Float32Array(total * 3),
    joints: new Uint8Array(total * 4),
    weights: new Float32Array(total * 4),
    uv: new Float32Array(total * 2),
    morphs: morphs.map(() => new Float32Array(total * 3)),
    slot: new Uint8Array(total),
    index: [],
    names: morphs,
    slots: prims.map((p) => p.getMaterial().getName()),
    textured: prims.some((p) => p.getAttribute('TEXCOORD_0')),
  };
  let at = 0;
  prims.forEach((p, i) => {
    const n = p.getAttribute('POSITION').getCount();
    all.position.set(p.getAttribute('POSITION').getArray(), at * 3);
    all.normal.set(p.getAttribute('NORMAL').getArray(), at * 3);
    all.joints.set(p.getAttribute('JOINTS_0').getArray(), at * 4);
    all.weights.set(p.getAttribute('WEIGHTS_0').getArray(), at * 4);
    const uv = p.getAttribute('TEXCOORD_0');
    if (uv) all.uv.set(uv.getArray(), at * 2);
    p.listTargets().forEach((t, k) => all.morphs[k].set(t.getAttribute('POSITION').getArray(), at * 3));
    all.slot.fill(i, at, at + n);
    for (const v of p.getIndices().getArray()) all.index.push(v + at);
    at += n;
  });
  all.index = new Uint32Array(all.index);
  return all;
}

function write(all, index) {
  const doc = new Document().setLogger(new Logger(Logger.Verbosity.WARN));
  const buffer = doc.createBuffer();
  const mesh = doc.createMesh('part');
  const used = all.morphs.map((m) =>
    index.some((v) => Math.hypot(m[v * 3], m[v * 3 + 1], m[v * 3 + 2]) > SMALL),
  );
  mesh.setExtras({ targetNames: all.names.filter((_, i) => used[i]) });
  const take = (from, size, list) => {
    const a = new from.constructor(list.length * size);
    list.forEach((v, i) => {
      for (let k = 0; k < size; k++) a[i * size + k] = from[v * size + k];
    });
    return a;
  };
  const accessor = (type, array) => doc.createAccessor().setType(type).setArray(array).setBuffer(buffer);
  all.slots.forEach((slot, s) => {
    const at = new Map();
    const list = [];
    const own = [];
    for (let i = 0; i < index.length; i += 3) {
      if (all.slot[index[i]] !== s) continue;
      for (let k = 0; k < 3; k++) {
        const v = index[i + k];
        if (!at.has(v)) {
          at.set(v, list.length);
          list.push(v);
        }
        own.push(at.get(v));
      }
    }
    if (!own.length) return;
    // Whole numbers that always add up to 255, so that no point drifts away from its bones.
    const w = take(all.weights, 4, list);
    const bytes = new Uint8Array(w.length);
    for (let i = 0; i < w.length; i += 4) {
      const q = [0, 1, 2, 3].map((k) => Math.round(w[i + k] * 255));
      q[0] += 255 - q[0] - q[1] - q[2] - q[3];
      bytes.set(q, i);
    }
    const p = doc
      .createPrimitive()
      .setMaterial(doc.createMaterial(slot).setDoubleSided(true))
      .setIndices(accessor('SCALAR', new Uint32Array(own)))
      .setAttribute('POSITION', accessor('VEC3', take(all.position, 3, list)))
      .setAttribute('NORMAL', accessor('VEC3', take(all.normal, 3, list)))
      .setAttribute('JOINTS_0', accessor('VEC4', take(all.joints, 4, list)))
      .setAttribute('WEIGHTS_0', accessor('VEC4', bytes).setNormalized(true));
    if (all.textured) p.setAttribute('TEXCOORD_0', accessor('VEC2', take(all.uv, 2, list)));
    all.morphs.forEach((m, i) => {
      if (used[i])
        p.addTarget(
          doc
            .createPrimitiveTarget(all.names[i])
            .setAttribute('POSITION', accessor('VEC3', take(m, 3, list))),
        );
    });
    mesh.addPrimitive(p);
  });
  doc.createScene().addChild(doc.createNode().setMesh(mesh));
  return doc;
}

const parts = readdirSync(`${cache}/raw`)
  .filter((f) => f.endsWith('.glb'))
  .map((f) => f.replace('.glb', ''));
const sizes = {};
for (const name of parts) {
  if (names.length && !names.includes(name)) continue;
  const all = gather(await io.read(`${cache}/raw/${name}.glb`));
  const line = [];
  for (const [i, cap] of triangles(name).entries()) {
    let index = all.index;
    if (index.length > cap * 3)
      // Counting the way each point faces keeps thin edges, such as hems, from folding over.
      [index] = MeshoptSimplifier.simplifyWithAttributes(
        index,
        all.position,
        3,
        all.normal,
        3,
        [0.3, 0.3, 0.3],
        null,
        cap * 3,
        [0.01, 0.05, 0.2][i],
      );
    const doc = write(all, index);
    await doc.transform(meshopt({ encoder: MeshoptEncoder, level: 'medium' }));
    const file = `${out}/${name}.lod${i}.glb`;
    await io.write(file, doc);
    line.push(`${index.length / 3} triangles ${Math.round(statSync(file).size / 1024)} KB`);
  }
  sizes[name] = line;
  console.log(name, line.join(' | '));
}
if (!names.length || !existsSync('src/world/avatar/rig.json')) {
  mkdirSync('src/world/avatar', { recursive: true });
  writeFileSync('src/world/avatar/rig.json', readFileSync(`${cache}/raw/rig.json`));
}

if (!names.length) await textures();
record();

async function textures() {
  // One tall picture holds every close-up surface, each 512 pixels square and one below another.
  const order = 'smooth neoprene cloth webbing knit fleece wool denim straw carbon shell skin'.split(' ');
  const S = 512;
  const tiles = [];
  for (const name of order) {
    const file = readdirSync(`${cache}/masters`).find((f) => f.startsWith(`${name}-`) && f.endsWith('.rgb'));
    const n = Number(file.match(/-(\d+)\.rgb$/)[1]);
    tiles.push(
      await sharp(readFileSync(`${cache}/masters/${file}`), { raw: { width: n, height: n, channels: 3 } })
        .resize(S, S, { kernel: 'cubic' })
        .raw()
        .toBuffer(),
    );
  }
  await sharp(Buffer.concat(tiles), { raw: { width: S, height: S * order.length, channels: 3 } })
    .webp({ quality: 76, smartSubsample: true })
    .toFile(`${out}/fabric.webp`);
  const line = (v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
  const curve = (v) => (v <= 0.0031308 ? v * 12.92 : 1.055 * v ** (1 / 2.4) - 0.055);
  /** Keeps only how light each strand is, so that one picture takes every colour of hair. */
  const grey = async (file, to, size) => {
    const { data, info } = await sharp(file)
      .resize(size, size)
      .ensureAlpha()
      .raw()
      .toBuffer({ resolveWithObject: true });
    let sum = 0;
    let n = 0;
    const light = new Float32Array(info.width * info.height);
    for (let i = 0; i < light.length; i++) {
      const [r, g, b, a] = data.subarray(i * 4, i * 4 + 4);
      light[i] = 0.3 * line(r / 255) + 0.59 * line(g / 255) + 0.11 * line(b / 255);
      sum += light[i] * a;
      n += a;
    }
    const mean = sum / n;
    for (let i = 0; i < light.length; i++) {
      const k = data[i * 4 + 3] < 10 ? 0.6 : 0.35 + 0.65 * Math.min(3, light[i] / mean);
      const v = Math.round(255 * curve(Math.min(1, 0.4 * k)));
      data.fill(v, i * 4, i * 4 + 3);
      // Faint edges would draw as pale outlines.
      data[i * 4 + 3] = Math.max(0, Math.round(((data[i * 4 + 3] - 50) * 255) / 205));
    }
    const img = sharp(data, { raw: { width: info.width, height: info.height, channels: 4 } });
    for (const [i, s] of (size > 512 ? [1024, 512, 256] : [512]).entries())
      await img
        .clone()
        .resize(s, s)
        .webp({ quality: 80, alphaQuality: 90 })
        .toFile(`${out}/${to}${size > 512 ? `.lod${i}` : ''}.webp`);
  };
  for (const [id, h] of Object.entries(sources.hair)) await grey(`${packs}/${h.picture}`, `hair-${id}`, 2048);
  await grey(`${packs}/${sources.brows}`, 'brows', 512);
  await grey(`${packs}/${sources.lashes}`, 'lashes', 512);
  await sharp(`${packs}/${sources.eyes}`)
    .resize(512, 512)
    .modulate({ saturation: 0.55, brightness: 0.85 })
    .webp({ quality: 88 })
    .toFile(`${out}/eyes.webp`);
  await skin();

  /**
   * The skin of the head, hands, forearms and lower legs, as a difference from the average skin colour.
   * The source picture covers a whole adult body. Every other part of it is painted over, and never leaves the cache.
   */
  async function skin() {
    const N = 2048;
    let path = '';
    let face = '';
    for (const part of parts.filter((p) => p.startsWith('skin-'))) {
      const all = gather(await io.read(`${cache}/raw/${part}.glb`));
      for (let i = 0; i < all.index.length; i += 3) {
        const p = [0, 1, 2].map((k) => {
          const v = all.index[i + k];
          return `${(all.uv[v * 2] * N).toFixed(1)} ${(all.uv[v * 2 + 1] * N).toFixed(1)}`;
        });
        path += `M${p.join('L')}Z`;
        if (part === 'skin-head' && [0, 1, 2].every((k) => all.position[all.index[i + k] * 3 + 2] > 0.085))
          face += `M${p.join('L')}Z`;
      }
    }
    const paint = (d) =>
      sharp(
        Buffer.from(
          `<svg xmlns="http://www.w3.org/2000/svg" width="${N}" height="${N}"><path d="${d}" fill="#fff" stroke="#fff" stroke-width="10" stroke-linejoin="round"/></svg>`,
        ),
      )
        .removeAlpha()
        .extractChannel(0)
        .raw()
        .toBuffer();
    const mask = await paint(path);
    const front = await paint(face);
    const src = await sharp(`${packs}/${sources.skin}`).removeAlpha().resize(N, N).raw().toBuffer();
    // The middle value of the face is taken as the colour of the skin.
    const middle = [0, 1, 2].map((c) => {
      const count = new Uint32Array(256);
      let n = 0;
      for (let i = 0; i < mask.length; i++)
        if (front[i] > 200) {
          count[src[i * 3 + c]]++;
          n++;
        }
      let v = 0;
      for (let sum = count[0]; sum < n / 2;) sum += count[++v];
      return line(v / 255);
    });
    const pixels = Buffer.alloc(N * N * 3);
    for (let i = 0; i < mask.length; i++)
      for (let c = 0; c < 3; c++) {
        const ratio = mask[i] > 200 ? line(src[i * 3 + c] / 255) / middle[c] : 1;
        pixels[i * 3 + c] = Math.round(255 * curve(Math.min(1, 0.6 * ratio)));
      }
    const img = sharp(pixels, { raw: { width: N, height: N, channels: 3 } });
    for (const [i, s] of [2048, 1024, 512].entries())
      await img.clone().resize(s, s).webp({ quality: 86 }).toFile(`${out}/skin.lod${i}.webp`);
  }
}

function record() {
  const human = {
    author: 'MakeHuman Community',
    licence: 'CC0',
    source: 'https://static.makehumancommunity.org/assets/assetpacks/makehuman_system_assets.html',
  };
  const own = { author: 'deepwonder', licence: 'project-made', source: 'tools/avatar' };
  const base = {
    author: 'MakeHuman Community and deepwonder',
    licence: 'CC0',
    source: 'https://github.com/makehumancommunity/mpfb2',
    changes:
      'Clothes, gear and skin shaped over the open MakeHuman body, made into child sizes and simplified',
  };
  const title = (f) => `Avatar: ${f.replace(/\.(glb|webp)$/, '').replaceAll('-', ' ')}`;
  const hair = (f) => {
    const h = sources.hair[f.replace(/^hair-/, '').replace(/\..*$/, '')];
    const from = h.author ? { author: h.author, licence: h.licence, source: h.source } : human;
    const note = h.licence === 'CC BY' ? '. The author gives the licence as CC-BY, with no version' : '';
    return {
      title: h.title ? `Avatar: ${h.title}` : title(f),
      ...from,
      changes: `Fitted to child sizes, simplified, and made grey so that it takes any colour${note}`,
    };
  };
  const files = [...new Set(readdirSync(out).map((f) => f.replace(/\.lod\d\./, '.')))].sort();
  const assets = JSON.parse(readFileSync('content/assets.json', 'utf8')).filter(
    (a) => !a.file.startsWith('avatar/'),
  );
  for (const f of files)
    assets.push({
      file: `avatar/${f}`,
      ...(f.startsWith('hair-')
        ? hair(f)
        : f === 'fabric.webp' || /^(chair|torch|arm|tank)-/.test(f)
          ? { title: title(f), ...own }
          : /^(eyes|brows|lashes|skin)\./.test(f) || /^(eyes|brows|lashes)/.test(f)
            ? { title: title(f), ...human, changes: 'Fitted to child sizes, simplified and compressed' }
            : { title: title(f), ...base }),
    });
  writeFileSync('content/assets.json', JSON.stringify(assets, null, 2) + '\n');
  const total = readdirSync(out).reduce((n, f) => n + statSync(`${out}/${f}`).size, 0);
  console.log(`${files.length} Avatar files ready, ${(total / 1e6).toFixed(1)} MB in all.`);
}
