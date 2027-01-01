import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';

/** One joint of an animal's skeleton, made by tools/models/body.py. */
export interface Joint {
  at: [number, number, number];
  axis: [number, number, number];
  /** The number of the joint that it hangs from, counted from 1. 0 is the body. */
  parent: number;
  /** While it moves: how far, when, and round what angle. Then the angle at rest, and how many times each beat. */
  move: [amp: number, phase: number, bias: number, rest: number, freq: number];
  /** The angle at even moments of one beat, instead of a wave. */
  keys?: number[];
  rests?: number[];
}
export interface Part {
  joints?: Joint[];
  geometry: THREE.BufferGeometry;
  material: THREE.MeshStandardMaterial;
}
const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
const cache = new Map<string, Promise<Part[]>>();
export const modelUrl = (name: string, lod: number) =>
  `${import.meta.env.BASE_URL}models/${name}.lod${lod}.glb`;

/** Loads one detail level of a model. The geometry already has every transform applied. */
export function loadModel(name: string, lod: number): Promise<Part[]> {
  const url = modelUrl(name, lod);
  let p = cache.get(url);
  if (!p) {
    p = loader.loadAsync(url).then((g) => {
      const parts: Part[] = [];
      g.scene.updateMatrixWorld(true);
      g.scene.traverse((o) => {
        const m = o as THREE.Mesh;
        if (!m.isMesh) return;
        // Compressed positions are small integers, so turn them into floats before moving them.
        const geometry = m.geometry.clone();
        for (const k of ['position', 'normal'] as const) {
          const a = geometry.getAttribute(k);
          if (!a) continue;
          const f = new Float32Array(a.count * 3);
          for (let i = 0; i < a.count; i++) {
            f[i * 3] = a.getX(i);
            f[i * 3 + 1] = a.getY(i);
            f[i * 3 + 2] = a.getZ(i);
          }
          geometry.setAttribute(k, new THREE.BufferAttribute(f, 3));
        }
        const bone = geometry.getAttribute('_bone');
        if (bone) {
          const f = new Float32Array(bone.count * 3);
          for (let i = 0; i < bone.count; i++) f.set([bone.getX(i), bone.getY(i), bone.getZ(i)], i * 3);
          geometry.setAttribute('_bone', new THREE.BufferAttribute(f, 3));
        }
        const own = (m.userData.joints ?? m.parent?.userData.joints) as string | undefined;
        const joints = bone && own ? (JSON.parse(own) as Joint[]) : undefined;
        geometry.applyMatrix4(m.matrixWorld);
        if (!geometry.getAttribute('normal')) geometry.computeVertexNormals();
        const material = m.material as THREE.MeshStandardMaterial;
        material.side = THREE.DoubleSide;
        for (const t of [material.map, material.normalMap]) if (t) t.anisotropy = 4;
        parts.push({ geometry, material, ...(joints && { joints }) });
      });
      return parts;
    });
    p.catch(() => cache.delete(url));
    cache.set(url, p);
  }
  return p;
}

/** Frees the memory used by one Dive Site's models when the Player leaves. */
export function releaseModels(keep: ReadonlySet<string>) {
  for (const [url, p] of cache) {
    const name = url.slice(url.lastIndexOf('/') + 1).replace(/\.lod\d\.glb$/, '');
    if (keep.has(name)) continue;
    cache.delete(url);
    void p.then((parts) => {
      for (const { geometry, material } of parts) {
        geometry.dispose();
        for (const t of [
          material.map,
          material.normalMap,
          material.emissiveMap,
          material.roughnessMap,
          material.metalnessMap,
          material.aoMap,
        ])
          t?.dispose();
        material.dispose();
      }
    });
  }
}

const textures = new THREE.TextureLoader();
const texCache = new Map<string, THREE.Texture>();
export function texture(name: string, colour: boolean) {
  let t = texCache.get(name);
  if (!t) {
    t = textures.load(`${import.meta.env.BASE_URL}textures/${name}.webp`);
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.anisotropy = 8;
    if (colour) t.colorSpace = THREE.SRGBColorSpace;
    texCache.set(name, t);
  }
  return t;
}
