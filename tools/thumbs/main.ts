// Draws one picture of each model for the Logbook. Run it with "pnpm thumbs".
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { loadModel, type Part } from '../../src/world/models';
import { look } from '../../src/world/looks';
import { sea, wet } from '../../src/world/wet';

const w = 560;
const h = 420;
const gl = new THREE.WebGLRenderer({ alpha: true, antialias: true, preserveDrawingBuffer: true });
gl.setSize(w, h);
gl.toneMapping = THREE.ACESFilmicToneMapping;
gl.toneMappingExposure = 1.2;
document.body.append(gl.domElement);

Object.assign(window, {
  /** `detail` is 0 for the closest version of the model, and 2 for the one seen from far away. `scale` makes a larger picture. */
  async draw(id: string, view: View = 'three-quarter', detail = 0, scale = 1) {
    gl.setSize(w * scale, h * scale);
    const url = await shoot(id, view, detail);
    gl.setSize(w, h);
    return url;
  },
  /** The same, with the movement that the game gives it. `phase` is the moment of its beat, and `rest` is 1 at rest.
   *  `pose` is how far it is through its special pose, such as a clam that closes. */
  move(id: string, view: View, detail: number, phase: number, rest: number, pose = 0) {
    return shoot(id, view, detail, [phase, rest, pose]);
  },
  /** A part of the Avatar, a Badge or an Upgrade, which are not among the other models. `file` is its path in public. */
  piece,
});

type View = 'three-quarter' | 'side' | 'above' | 'front' | 'below' | 'back';
async function shoot(id: string, view: View, detail: number, move?: [number, number, number]) {
  {
    const scene = new THREE.Scene();
    scene.add(new THREE.HemisphereLight('#eef8ff', '#6f8a8f', 2.3));
    const sun = new THREE.DirectionalLight('#ffffff', 2.8);
    sun.position.set(2, 4, 3);
    scene.add(sun);
    const g = new THREE.Group();
    for (const p of await loadModel(look(id).model ?? id, detail))
      g.add(move ? moving(id, p, move) : new THREE.Mesh(p.geometry, p.material));
    scene.add(g);
    const flat = new Set([
      'manta-ray',
      'southern-stingray',
      'marbled-ray',
      'common-starfish',
      'green-turtle',
      'loggerhead-turtle',
      'archelon',
      'shore-crab',
      'brown-crab',
      'sargassum-crab',
      'vent-crab',
      'king-crab',
      'ischyrhiza',
      'toxochelys',
      'purple-sea-urchin',
    ]).has(id);
    // It stands, as in a field guide. The emperor penguin lies flat, because F86 draws its bones over its picture.
    const stands = id === 'adelie-penguin' && view === 'three-quarter';
    if (stands) g.rotation.set(Math.PI / 2 - 0.12, 0, -2.2, 'YXZ');
    else if (view === 'side') g.rotation.y = Math.PI / 2;
    else if (view === 'above') g.rotation.set(Math.PI / 2, 0, Math.PI / 2, 'ZXY');
    else if (view === 'below') g.rotation.set(-Math.PI / 2, 0, Math.PI / 2, 'ZXY');
    else if (view === 'front') g.rotation.y = Math.PI;
    else g.rotation.set(flat ? 0.75 : 0.18, Math.PI / 2 + 0.6, 0, 'XYZ');
    return photograph(scene, g);
  }
}

/** Fits the picture round the model. */
function photograph(scene: THREE.Scene, g: THREE.Object3D) {
  g.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(g, true);
  const c = box.getCenter(new THREE.Vector3());
  const s = box.getSize(new THREE.Vector3());
  const k = Math.max(s.x / w, s.y / h) * 0.53;
  const cam = new THREE.OrthographicCamera(-w * k, w * k, h * k, -h * k, 0.01, 20);
  cam.position.set(c.x, c.y, c.z + 5);
  gl.render(scene, cam);
  return gl.domElement.toDataURL('image/png');
}

const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
const pictures = new THREE.TextureLoader();
const MAIN: Record<string, string> = {
  main: '#1f8a8c',
  accent: '#e9a23b',
  trim: '#1d2225',
  glow: '#fff3c4',
  skin: '#c98d68',
  hair: '#5a3825',
};
const FIXED: Record<string, string> = { brass: '#c79f45', plastic: '#d9dcdc', patch: '#3b5f8a' };
/** The game gives the parts of the Avatar their colours as it draws them, so here they get plain ones. */
async function paint(file: string, name: string) {
  const [slot, kind] = name.split(':');
  const metal = kind === 'metal' || kind === 'brass';
  const m = new THREE.MeshStandardMaterial({
    color: slot === 'fixed' ? (FIXED[kind] ?? '#c3c9cd') : (MAIN[slot] ?? '#c3c9cd'),
    roughness: metal ? 0.3 : 0.7,
    metalness: metal ? 1 : 0,
    side: THREE.DoubleSide,
  });
  const from = {
    hair: file.replace('.glb', '.webp'),
    brow: 'avatar/brows.webp',
    lash: 'avatar/lashes.webp',
    eye: 'avatar/eyes.webp',
    skin: 'avatar/skin.lod0.webp',
  }[kind];
  if (from) {
    const map = await pictures.loadAsync(`/${from}`);
    map.flipY = false;
    map.wrapS = map.wrapT = THREE.RepeatWrapping;
    map.colorSpace = THREE.SRGBColorSpace;
    m.map = map;
    // Hair, eyebrows and eyelashes are strips with a picture of strands. Their colour is in the material.
    if (kind === 'hair' || kind === 'brow' || kind === 'lash') {
      m.alphaTest = 0.4;
      if (kind === 'lash') m.color.set('#15100d');
      else m.color.multiplyScalar(2);
    } else if (kind === 'eye') m.color.set('#ffffff');
  }
  if (kind === 'glass' && slot === 'fixed')
    Object.assign(m, { transparent: true, opacity: 0.35, roughness: 0.05, depthWrite: false });
  return m;
}
async function piece(file: string, view: View, scale = 1) {
  gl.setSize(w * scale, h * scale);
  const scene = new THREE.Scene();
  const room = new THREE.PMREMGenerator(gl);
  scene.environment = room.fromScene(new RoomEnvironment(), 0.04).texture;
  const sun = new THREE.DirectionalLight('#ffffff', 1.6);
  sun.position.set(2, 4, 5);
  scene.add(sun);
  const g = (await loader.loadAsync(`/${file}`)).scene;
  const meshes: THREE.Mesh[] = [];
  g.traverse((o) => {
    if ((o as THREE.Mesh).isMesh) meshes.push(o as THREE.Mesh);
  });
  if (file.startsWith('avatar/'))
    for (const m of meshes) m.material = await paint(file, (m.material as THREE.Material).name);
  scene.add(g);
  // These face +z, the other way from the animals.
  const turn = { 'three-quarter': -0.6, side: -Math.PI / 2, front: 0, above: 0, below: 0, back: Math.PI }[
    view
  ];
  g.rotation.set(view === 'three-quarter' ? 0.15 : view === 'above' ? Math.PI / 2 : 0, turn, 0);
  const url = photograph(scene, g);
  scene.environment.dispose();
  room.dispose();
  gl.setSize(w, h);
  return url;
}

/** One animal, drawn as the game draws it, without any water in the way. */
function moving(id: string, p: Part, [phase, rest, pose]: [number, number, number]) {
  sea.uHaze.value = sea.uCaustic.value = 0;
  sea.uAbsorb.value.set(0, 0, 0);
  const l = look(id);
  const geometry = p.geometry.clone();
  const at = new Float32Array([phase, rest ? 0.12 : 1, p.joints ? rest : pose, 1]);
  geometry.setAttribute('aMove', new THREE.InstancedBufferAttribute(at, 4));
  const material = wet(p.material.clone(), { motion: l.motion, pose: l.pose, joints: p.joints, fades: true });
  const m = new THREE.InstancedMesh(geometry, material, 1);
  m.setMatrixAt(0, new THREE.Matrix4());
  m.frustumCulled = false;
  return m;
}
