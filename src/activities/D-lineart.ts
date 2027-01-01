import * as THREE from 'three';
import { look } from '../world/looks';
import { loadModel } from '../world/models';

const W = 1500;
const H = 1125;
const FLAT = new Set(
  'manta-ray southern-stingray marbled-ray common-starfish green-turtle loggerhead-turtle archelon shore-crab brown-crab sargassum-crab vent-crab king-crab purple-sea-urchin'.split(
    ' ',
  ),
);
const done = new Map<string, Promise<string>>();

/** A line drawing made from the Creature's own model: its outline, its folds and the edges of its markings. */
export function lineArt(id: string): Promise<string> {
  let p = done.get(id);
  if (!p) {
    p = trace(id);
    p.catch(() => done.delete(id));
    done.set(id, p);
  }
  return p;
}
async function trace(id: string) {
  const parts = await loadModel(look(id).model ?? id, 0);
  const gl = new THREE.WebGLRenderer({ antialias: false, alpha: true });
  const target = new THREE.WebGLRenderTarget(W, H, { minFilter: THREE.NearestFilter });
  const scene = new THREE.Scene();
  const group = new THREE.Group();
  const meshes = parts.map((x) => new THREE.Mesh(x.geometry));
  group.add(...meshes);
  scene.add(group);
  group.rotation.set(FLAT.has(id) ? 0.75 : 0.18, Math.PI / 2 + 0.6, 0, 'XYZ');
  group.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(group, true);
  const c = box.getCenter(new THREE.Vector3());
  const s = box.getSize(new THREE.Vector3());
  const k = Math.max(s.x / W, s.y / H) * 0.54;
  const cam = new THREE.OrthographicCamera(-W * k, W * k, H * k, -H * k, 0.01, 20);
  cam.position.set(c.x, c.y, c.z + 5);
  const read = (make: (i: number) => THREE.Material) => {
    const mats = meshes.map((_, i) => make(i));
    meshes.forEach((m, i) => (m.material = mats[i]));
    gl.setRenderTarget(target);
    gl.setClearColor(0x000000, 0);
    gl.clear();
    gl.render(scene, cam);
    const out = new Uint8Array(W * H * 4);
    gl.readRenderTargetPixels(target, 0, 0, W, H, out);
    for (const m of mats) m.dispose();
    return out;
  };
  const colour = read(
    (i) =>
      new THREE.MeshBasicMaterial({
        map: parts[i].material.map,
        color: parts[i].material.color,
        vertexColors: parts[i].material.vertexColors,
        side: THREE.DoubleSide,
      }),
  );
  const near = 5 - s.z / 2 - 0.02;
  const shape = read(
    () =>
      new THREE.ShaderMaterial({
        side: THREE.DoubleSide,
        uniforms: { near: { value: near }, range: { value: s.z + 0.04 } },
        vertexShader:
          'varying vec3 n; varying float d; void main(){ n = normalMatrix * normal; vec4 p = modelViewMatrix * vec4(position,1.); d = -p.z; gl_Position = projectionMatrix * p; }',
        fragmentShader:
          'varying vec3 n; varying float d; uniform float near; uniform float range; void main(){ vec3 m = normalize(n); if(!gl_FrontFacing) m = -m; float v = clamp((d-near)/range,0.,1.)*255.; gl_FragColor = vec4(m.x*.5+.5, m.y*.5+.5, floor(v)/255., fract(v)*.9+.1); }',
      }),
  );
  target.dispose();
  gl.dispose();
  gl.forceContextLoss();
  return draw(colour, shape, s.z);
}

const blur = (a: Float32Array, r: number) => {
  const b = new Float32Array(a.length);
  for (const [src, dst, step, line, n, m] of [
    [a, b, 1, W, W, H],
    [b, a, W, 1, H, W],
  ] as const)
    for (let j = 0; j < m; j++) {
      let sum = 0;
      const o = j * line;
      for (let i = -r; i <= r; i++) sum += src[o + Math.max(0, Math.min(n - 1, i)) * step];
      for (let i = 0; i < n; i++) {
        dst[o + i * step] = sum / (2 * r + 1);
        sum += src[o + Math.min(n - 1, i + r + 1) * step] - src[o + Math.max(0, i - r) * step];
      }
    }
};

function draw(colour: Uint8Array, shape: Uint8Array, deep: number) {
  const N = W * H;
  const inside = new Uint8Array(N);
  for (let i = 0; i < N; i++) inside[i] = shape[i * 4 + 3] > 5 ? 1 : 0;
  const line = new Uint8Array(N);
  const fold = new Uint8Array(N);
  const z = (i: number) => (shape[i * 4 + 2] + (shape[i * 4 + 3] / 255 - 0.1) / 0.9) * (deep / 255);
  const area = inside.reduce((n, v) => n + v, 0);
  for (let y = 2; y < H - 2; y++)
    for (let x = 2; x < W - 2; x++) {
      const i = y * W + x;
      if (!inside[i]) continue;
      if (!inside[i - 1] || !inside[i + 1] || !inside[i - W] || !inside[i + W]) {
        line[i] = 1;
        continue;
      }
    }
  // One part passing in front of another. Only the larger steps are drawn where there are very many.
  for (let gap = 0.028, tries = 0; tries < 5; gap *= 1.6, tries++) {
    fold.fill(0);
    let n = 0;
    for (let i = 2 * W; i < N - 2 * W; i++) {
      if (!inside[i] || !inside[i - 2] || !inside[i + 2] || !inside[i - 2 * W] || !inside[i + 2 * W])
        continue;
      if (
        Math.abs(z(i - 2) + z(i + 2) - 2 * z(i)) > gap ||
        Math.abs(z(i - 2 * W) + z(i + 2 * W) - 2 * z(i)) > gap
      ) {
        fold[i] = 1;
        n++;
      }
    }
    if (n < area * 0.035) break;
  }
  // The edges of markings, from smoothed colour so that fine speckles are left out.
  const strong = new Float32Array(N);
  const bands: Float32Array[] = [];
  for (const f of [
    (r: number, g: number, b: number) => 0.3 * r + 0.59 * g + 0.11 * b,
    (r: number, g: number, b: number) => (r - b) * 0.6 + (g - b) * 0.1,
  ]) {
    const a = new Float32Array(N);
    const w = new Float32Array(N);
    for (let i = 0; i < N; i++)
      if (inside[i]) {
        a[i] = f(colour[i * 4], colour[i * 4 + 1], colour[i * 4 + 2]);
        w[i] = 1;
      }
    for (const r of [4, 4, 3]) {
      blur(a, r);
      blur(w, r);
    }
    for (let i = 0; i < N; i++) a[i] = w[i] > 0.02 ? a[i] / w[i] : 0;
    bands.push(a);
  }
  const dir = new Uint8Array(N);
  for (let y = 9; y < H - 9; y++)
    for (let x = 9; x < W - 9; x++) {
      const i = y * W + x;
      if (!inside[i]) continue;
      let best = 0;
      for (const a of bands) {
        const gx = a[i + 2] - a[i - 2];
        const gy = a[i + 2 * W] - a[i - 2 * W];
        const m = Math.hypot(gx, gy);
        if (m <= best) continue;
        best = m;
        const q = Math.round((Math.atan2(gy, gx) / Math.PI) * 4 + 8) % 4;
        dir[i] = q;
      }
      strong[i] = best;
    }
  const STEP = [1, W + 1, W, W - 1];
  const weak = new Uint8Array(N);
  // Lines are kept when they are long and clear at some point along them.
  const seen = new Uint8Array(N);
  const keep = (from: Uint8Array, least: number, clear: number) => {
    seen.fill(0);
    const stack: number[] = [];
    for (let i = W; i < N - W; i++) {
      if (!from[i] || seen[i]) continue;
      const run = [i];
      seen[i] = 1;
      stack.push(i);
      let sure = 0;
      while (stack.length) {
        const j = stack.pop()!;
        if (from[j] >= clear) sure++;
        for (const d of [1, -1, W, -W, W + 1, W - 1, -W + 1, -W - 1]) {
          const k = j + d;
          if (k > 0 && k < N && from[k] && !seen[k]) {
            seen[k] = 1;
            stack.push(k);
            run.push(k);
          }
        }
      }
      if (run.length < least || sure < run.length * 0.25) for (const j of run) from[j] = 0;
    }
  };
  keep(line, 60, 1);
  keep(fold, 150, 1);
  // A busy skin pattern gets fewer lines, so that there is room to colour.
  for (let least = 5.5, tries = 0; tries < 7; least *= 1.35, tries++) {
    weak.fill(0);
    for (let i = 2 * W; i < N - 2 * W; i++) {
      const m = strong[i];
      if (m < least) continue;
      const s = STEP[dir[i]];
      if (m >= strong[i + s] && m > strong[i - s]) weak[i] = m > least * 2 ? 2 : 1;
    }
    keep(weak, 60 + tries * 8, 2);
    if (weak.reduce((n, v) => n + (v ? 1 : 0), 0) < area * 0.0135) break;
  }
  // Thicken, then smooth, so that the lines print cleanly.
  const ink = new Float32Array(N);
  const dab = (i: number, r: number) => {
    for (let y = -r; y <= r; y++)
      for (let x = -r; x <= r; x++) {
        const j = i + y * W + x;
        if (x * x + y * y <= r * r + 1 && j >= 0 && j < N) ink[j] = 1;
      }
  };
  // Many thin parts, such as tentacles, need thinner lines.
  const fine = line.reduce((n, v) => n + v, 0) > area * 0.09;
  for (let i = 0; i < N; i++) {
    if (line[i]) dab(i, fine ? 1 : 3);
    else if (fold[i]) dab(i, fine ? 1 : 2);
    else if (weak[i]) dab(i, 2);
  }
  blur(ink, 2);
  blur(ink, 1);
  const c = document.createElement('canvas');
  c.width = W;
  c.height = H;
  const g = c.getContext('2d')!;
  const im = g.createImageData(W, H);
  for (let y = 0; y < H; y++)
    for (let x = 0; x < W; x++) {
      const v = ink[(H - 1 - y) * W + x];
      const o = (y * W + x) * 4;
      im.data[o + 3] = Math.max(0, Math.min(1, (v - 0.32) * 4)) * 255;
    }
  g.putImageData(im, 0, 0);
  return c.toDataURL('image/png');
}
