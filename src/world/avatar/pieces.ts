import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';

/** The part of a model that has one colour and one surface, as plain numbers in metres. */
export interface Piece {
  /** Which colour it takes: main, accent, trim, fixed, glow, skin or hair. */
  slot: string;
  material: string;
  position: Float32Array;
  normal: Float32Array;
  joints: Uint16Array;
  weights: Float32Array;
  uv: Float32Array | null;
  index: Uint32Array;
  /** How far each point moves for another body or face. */
  morphs: Record<string, Float32Array>;
}

const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
const cache = new Map<string, Promise<Piece[]>>();
export const avatarUrl = (file: string) => `${import.meta.env.BASE_URL}avatar/${file}`;

type Attribute = THREE.BufferAttribute | THREE.InterleavedBufferAttribute;
const floats = (a: Attribute, size: number, to: (v: THREE.Vector3) => void) => {
  const out = new Float32Array(a.count * size);
  const v = new THREE.Vector3();
  for (let i = 0; i < a.count; i++) {
    v.fromBufferAttribute(a, i);
    to(v);
    v.toArray(out, i * size);
  }
  return out;
};
function read(m: THREE.Mesh): Piece {
  const g = m.geometry;
  const flat = (a: Attribute, make: (n: number) => Float32Array | Uint16Array) => {
    const out = make(a.count * a.itemSize);
    for (let i = 0; i < a.count; i++)
      for (let k = 0; k < a.itemSize; k++) out[i * a.itemSize + k] = a.getComponent(i, k);
    return out;
  };
  // Compressed positions are small whole numbers, and the mesh holds their true size and place.
  const place = m.matrixWorld;
  const turn = new THREE.Matrix3().setFromMatrix4(place);
  const uv = g.getAttribute('uv');
  const [slot, material] = (m.material as THREE.Material).name.split(':');
  const morphs: Piece['morphs'] = {};
  for (const [name, i] of Object.entries(m.morphTargetDictionary ?? {}))
    morphs[name] = floats(g.morphAttributes.position![i], 3, (v) => v.applyMatrix3(turn));
  return {
    slot,
    material,
    position: floats(g.getAttribute('position'), 3, (v) => v.applyMatrix4(place)),
    normal: floats(g.getAttribute('normal'), 3, (v) => v.normalize()),
    joints: flat(g.getAttribute('skinIndex'), (n) => new Uint16Array(n)) as Uint16Array,
    weights: flat(g.getAttribute('skinWeight'), (n) => new Float32Array(n)) as Float32Array,
    uv: uv ? (flat(uv, (n) => new Float32Array(n)) as Float32Array) : null,
    index: Uint32Array.from(g.getIndex()!.array),
    morphs,
  };
}
/** Reads the pieces of a loaded model. */
export function piecesOf(scene: THREE.Object3D): Piece[] {
  const out: Piece[] = [];
  scene.updateMatrixWorld(true);
  scene.traverse((o) => {
    if ((o as THREE.Mesh).isMesh) out.push(read(o as THREE.Mesh));
  });
  return out;
}

/** Loads one model. Without a connection it uses the lightest version, which is always kept on the device. */
export function loadPieces(name: string, level: number): Promise<Piece[]> {
  const url = avatarUrl(`${name}.lod${level}.glb`);
  let p = cache.get(url);
  if (!p) {
    p = loader
      .loadAsync(url)
      .then((g) => {
        const pieces = piecesOf(g.scene);
        g.scene.traverse((o) => (o as THREE.Mesh).geometry?.dispose());
        return pieces;
      })
      .catch((e: unknown) => {
        cache.delete(url);
        if (level < 2) return loadPieces(name, 2);
        throw e;
      });
    cache.set(url, p);
  }
  return p;
}

const pictures = new Map<string, Promise<THREE.Texture>>();
export function picture(file: string, colour: boolean): Promise<THREE.Texture> {
  const url = avatarUrl(file);
  let p = pictures.get(url);
  if (!p) {
    p = new THREE.TextureLoader()
      .loadAsync(url)
      .then((t) => {
        t.flipY = false;
        t.anisotropy = 8;
        t.wrapS = t.wrapT = THREE.RepeatWrapping;
        if (colour) t.colorSpace = THREE.SRGBColorSpace;
        return t;
      })
      .catch((e: unknown) => {
        pictures.delete(url);
        const low = file.replace(/\.lod[01]\./, '.lod2.');
        if (low !== file) return picture(low, colour);
        throw e;
      });
    pictures.set(url, p);
  }
  return p;
}

const LAYERS = 12;
let weave: Promise<THREE.DataArrayTexture> | null = null;
/** The close-up surfaces, one below another in one picture, as the layers of one texture. */
export function fabric(): Promise<THREE.DataArrayTexture> {
  weave ??= new THREE.ImageLoader()
    .loadAsync(avatarUrl('fabric.webp'))
    .then((img) => {
      const c = document.createElement('canvas');
      const size = (c.width = img.width);
      c.height = img.height;
      const g = c.getContext('2d', { willReadFrequently: true })!;
      g.drawImage(img, 0, 0);
      const data = new Uint8Array(g.getImageData(0, 0, size, size * LAYERS).data.buffer);
      const t = new THREE.DataArrayTexture(data, size, size, LAYERS);
      t.wrapS = t.wrapT = THREE.RepeatWrapping;
      t.magFilter = THREE.LinearFilter;
      t.minFilter = THREE.LinearMipmapLinearFilter;
      t.generateMipmaps = true;
      t.anisotropy = 4;
      t.needsUpdate = true;
      return t;
    })
    .catch((e: unknown) => {
      weave = null;
      throw e;
    });
  return weave;
}
