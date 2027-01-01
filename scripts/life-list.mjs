// Writes docs/research/supporting-life-models.md, the list of every model of Supporting Life, from its content and its files:
//   node scripts/life-list.mjs
import { readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';

const FILE = 'docs/research/supporting-life-models.md';
const read = (f) => JSON.parse(readFileSync(f, 'utf8'));
const all = (d) => readdirSync(d).map((f) => read(`${d}/${f}`));
const sources = Object.assign({}, ...all('content/sources'));
const life = all('content/life').flat();
await MeshoptDecoder.ready;
const io = new NodeIO()
  .registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ 'meshopt.decoder': MeshoptDecoder });

const models = {};
for (const id of new Set(life.map((l) => l.model ?? l.look?.model ?? l.id))) {
  const levels = [];
  let bytes = 0;
  let texture = 0;
  for (const lod of [0, 1, 2]) {
    const f = `public/models/${id}.lod${lod}.glb`;
    const root = (await io.read(f)).getRoot();
    bytes += statSync(f).size;
    if (!lod) texture = Math.max(0, ...root.listTextures().map((t) => t.getSize()?.[0] ?? 0));
    const triangles = root
      .listMeshes()
      .flatMap((m) => m.listPrimitives())
      .reduce((n, p) => n + (p.getIndices() ?? p.getAttribute('POSITION')).getCount() / 3, 0);
    levels.push(Math.round(triangles).toLocaleString('en-GB'));
  }
  models[id] = { levels, bytes, texture };
}
const cell = (s) => String(s).replaceAll('|', '/').replaceAll('\n', ' ');
const link = (id) => `[${cell(sources[id]?.publisher ?? sources[id]?.title ?? id)}](${sources[id]?.url})`;
const row = (l) => {
  const m = models[l.model ?? l.look?.model ?? l.id];
  const refs = l.references.map((r, i) => `[${i + 1}](${r.url})`).join(', ');
  return `| ${cell(l.name)} | *${cell(l.species)}* | ${l.size.metres} m ${l.size.measure} | ${m.levels.join(' / ')} | ${m.texture} | ${(m.bytes / 1e6).toFixed(2)} | ${cell(l.lives.note)} ${link(l.lives.source)} | ${refs} |`;
};
const places = [...all('content/sites'), { id: 'boat', name: 'On the Boat' }];
const sections = places
  .map((s) => ({ s, here: life.filter((l) => l.site === s.id) }))
  .filter(({ here }) => here.length)
  .map(({ s, here }) => {
    const bytes = here.reduce((n, l) => n + models[l.model ?? l.look?.model ?? l.id].bytes, 0);
    const count = (k) => here.filter((l) => l.kind === k).length;
    return `## ${s.name}\n\n${count('animal')} animals and ${count('thing')} other things, ${(bytes / 1e6).toFixed(1)} MB in all.\n\n| Model | Species | Size | Triangles: High / Medium / Low | Texture on High | MB | Where it lives | Compared with |\n|---|---|---|---|---|---|---|---|\n${here.map(row).join('\n')}`;
  });
const text = `# Supporting Life: models and sources

This page is made by \`node scripts/life-list.mjs\` from \`content/life\` and the model files, so do not edit it by hand.

It lists ${life.length} kinds and ${Object.keys(models).length} models. Each was made for this project in Blender, by \`tools/models/life\`, and is recorded as project-made in \`content/assets.json\`. No model or picture was taken from anywhere else. What each reference was used for is in the model's entry in \`content/life\`.

[Another page](supporting-life.md) says what is not proven about those from issues #354 to #363.

**The owner has not approved these models yet.** That is done with \`pnpm review\`, which saves the answers in \`docs/research/owner-review.json\`.

${sections.join('\n\n')}
`;
writeFileSync(FILE, text);
console.log(`${FILE}: ${life.length} models`);
