import * as THREE from 'three';
import type { Joint } from './models';

/** Values shared by every material in the scene. The Dive updates them once a frame. */
export const sea = {
  uTime: { value: 0 },
  /** How much light each metre of water takes away, for red, green and blue. */
  uAbsorb: { value: new THREE.Vector3(0.09, 0.035, 0.025) },
  uWater: { value: new THREE.Color('#0b6fa4') },
  uHaze: { value: 0.03 },
  uCaustic: { value: 1 },
  /** 1 when the camera is under water. */
  uUnder: { value: 1 },
  uSway: { value: 1 },
  /** A mode for looking through an animal's senses: 0 off, 1 shark, 2 echolocation. */
  uSense: { value: 0 },
  uPing: { value: 99 },
  /** Holes cut through the ice: x, z and radius. */
  uHoles: { value: Array.from({ length: 3 }, () => new THREE.Vector3(1e6, 1e6, 0)) },
  /** The lamp beside the camera, for things that are lit without a standard material, such as smoke. */
  uLamp: { value: 0 },
  uAim: { value: new THREE.Vector3(0, 0, -1) },
};
/** Water is brighter towards the surface and darker below. The backdrop and the haze share this, so there is no seam. */
export const TONE = `vec3 tone(vec3 water, vec3 dir) { return water * mix(0.42, 2.1, smoothstep(-0.75, 1.0, dir.y)); }`;

export type Motion =
  | 'none'
  | 'fish'
  | 'whale'
  | 'wings'
  | 'turtle'
  | 'paddles'
  | 'tail'
  | 'penguin'
  | 'seal'
  | 'arms'
  | 'octopus'
  | 'jelly'
  | 'pulse'
  | 'ears'
  | 'whip'
  | 'crawl'
  | 'sway'
  | 'plant'
  | 'diver'
  | 'hold'
  | 'heave'
  | 'eel'
  | 'ripple'
  | 'sweep'
  | 'squid';

// Every model faces -z and is one unit long, so these work for any species.
const MOVE: Record<Motion, string> = {
  none: '',
  fish: 'float k = smoothstep(-0.35, 0.55, p.z); p.x += sin(ph - p.z * 5.5) * k * k * 0.13 * am;',
  whale:
    'float k = smoothstep(-0.25, 0.55, p.z); p.y += sin(ph - p.z * 3.6) * k * k * 0.12 * am; float f = smoothstep(0.1, 0.32, abs(p.x)) * step(p.z, 0.2); p.y += sin(ph * 0.5) * f * 0.05;',
  wings:
    'float k = pow(abs(p.x) * 2.0, 1.6); p.y += (sin(ph - abs(p.x) * 2.4) * 0.24 + 0.03) * k * am; p.x *= 1.0 - 0.1 * k * abs(sin(ph));',
  turtle:
    'float k = smoothstep(0.17, 0.5, abs(p.x)) * smoothstep(0.15, -0.1, p.z); p.y += sin(ph - abs(p.x) * 2.0) * k * 0.3 * am; p.z += cos(ph) * k * 0.09 * am; float b = smoothstep(0.13, 0.3, abs(p.x)) * smoothstep(0.1, 0.35, p.z); p.y += sin(ph + 1.5) * b * 0.05;',
  // Four paddles, the back pair a moment behind the front, and a long neck that hardly bends.
  paddles:
    'float k = smoothstep(0.05, 0.19, abs(p.x)); p.y += sin(ph - abs(p.x) * 5.0 - step(0.33, p.z) * 1.7) * k * 0.075 * am; float n = smoothstep(0.1, -0.5, p.z); p.x += sin(ph * 0.35 + p.z * 2.5) * n * n * 0.025;',
  // A stiff body driven by the tail alone.
  tail: 'float k = smoothstep(0.05, 0.5, p.z); p.x += sin(ph - p.z * 3.4) * k * k * 0.1 * am; float f = smoothstep(0.12, 0.28, abs(p.x)) * step(p.z, 0.05); p.y += sin(ph * 0.5) * f * 0.03;',
  penguin: 'float k = smoothstep(0.17, 0.4, abs(p.x)); p.y += sin(ph) * k * 0.16 * am;',
  seal: 'float k = smoothstep(-0.1, 0.55, p.z); p.x += sin(ph - p.z * 4.5) * k * k * 0.12 * am; p.y -= po * 0.05 * smoothstep(0.0, -0.5, p.z);',
  arms: 'float k = smoothstep(0.0, 0.5, p.z); p.x += sin(ph - p.z * 9.0 + p.y * 14.0) * k * 0.06; p.y += cos(ph * 0.8 - p.z * 8.0 + p.x * 14.0) * k * 0.06; p.xy *= 1.0 + k * (0.35 * sin(ph * 0.5) * (1.0 - po) - 0.45 * po);',
  // The arms spread from the mouth and ripple as it crawls. To jet, the whole crown tips over until the mouth points
  // backwards, and the arms close behind it like an umbrella. `body` is the head and mantle, which keep their shape.
  octopus: `vec2 c = vec2(p.x, p.z - 0.042); float r = length(c); float th = atan(c.x, c.y);
    float neck = smoothstep(-0.09, 0.04, p.z); float edge = mix(-0.045, 0.015, neck); float body = smoothstep(edge, edge + mix(0.018, 0.05, neck), p.y);
    float far = smoothstep(0.12, 0.5, r); float walk = am * (1.0 - po);
    float t = th + sin(ph - r * 11.0 + cos(th * 2.0) * 2.0) * 0.16 * far * walk;
    float h = p.y + 0.06 + max(0.0, sin(ph - r * 7.0 + th * 2.0)) * 0.035 * far * walk + sin(ph * 2.0 - r * 9.0) * 0.02 * far * po;
    float close = 0.94 * po; float ring = r - close * (r - 0.075 * tanh(r / 0.075)); float lean = po * 1.45 * smoothstep(0.02, 0.13, r);
    float drop = (r - ring) * sqrt((2.0 - close) / max(close, 0.001));
    float tip = po * 1.5708; vec3 up = vec3(0.0, cos(tip), -sin(tip)); vec3 ahead = vec3(0.0, sin(tip), cos(tip));
    vec3 out_ = vec3(sin(t), 0.0, 0.0) + ahead * cos(t);
    vec3 arm = mix(vec3(0.0, -0.06, 0.042), vec3(0.0, 0.01, 0.03), po) + out_ * (ring + h * sin(lean)) + up * (h * cos(lean) - drop);
    float bag = 1.0 + (0.025 + 0.07 * po) * sin(ph * (1.0 + po)) * smoothstep(0.02, -0.15, p.z);
    p = mix(arm, vec3(p.x * bag, 0.04 + (p.y - 0.04) * bag, p.z), body);`,
  jelly:
    'float q = sin(ph); float k = smoothstep(0.25, -0.05, p.y); p.xz *= 1.0 + q * 0.12 * k; p.y += q * 0.03; float t = smoothstep(0.0, -0.6, p.y); p.x += sin(ph * 0.5 + p.y * 5.0) * t * 0.12; p.z += cos(ph * 0.4 + p.y * 4.0) * t * 0.12;',
  // A bell at the very top of a long model. It closes quickly and opens slowly, and the arms follow a moment later.
  pulse:
    'float q = sin(ph + 0.55 * sin(ph)); float k = smoothstep(0.5, 0.3, p.y); float b = smoothstep(0.02, 0.26, p.y); p.xz *= 1.0 - (q * 0.13 + 0.02) * k * b; p.y += q * 0.022 * (1.0 - k) + q * 0.03 * k * b; float t = smoothstep(0.24, -0.5, p.y); p.x += sin(ph * 0.5 + p.y * 7.0) * t * 0.055; p.z += cos(ph * 0.4 + p.y * 5.5) * t * 0.055; p.y += sin(ph - 1.1 + p.y * 3.0) * t * 0.02;',
  // Two long fins beat up and down beside a soft body, and the arms trail behind. `q` runs from the top of the body to the arms.
  ears: 'float q = 0.571 + 0.786 * p.z - 0.55 * p.y; float k = smoothstep(0.165, 0.48, abs(p.x)) * (1.0 - smoothstep(0.38, 0.48, q)); float w = smoothstep(0.5, 1.0, q); float b = sin(ph - abs(p.x) * 1.6) * 0.36 * k * am + sin(ph * 0.5 - q * 4.0) * 0.035 * w - sin(ph) * 0.012; p.y += b * 0.82; p.z += b * 0.57; p.x *= 1.0 - 0.14 * k * abs(sin(ph)) + 0.08 * w * sin(ph * 0.5);',
  // A stiff head, and waves that grow along a very long tail.
  whip: 'float k = smoothstep(-0.25, 0.5, p.z); p.x += sin(ph - p.z * 9.0) * k * k * 0.1 * (0.5 + 0.5 * am);',
  crawl:
    'float k = smoothstep(0.1, 0.45, abs(p.x)) * step(p.y, 0.12); p.z += sin(ph * 2.0 + floor(p.z * 9.0) * 2.1 + step(0.0, p.x) * 3.1) * k * 0.05 * am; p.y += max(0.0, cos(ph * 2.0 + floor(p.z * 9.0) * 2.1 + step(0.0, p.x) * 3.1)) * k * 0.03 * am;',
  sway: 'float k = max(0.0, p.y + 0.35); p.x += sin(ph * 0.7 + p.z * 5.0) * k * k * 0.12; p.z += cos(ph * 0.55 + p.x * 5.0) * k * k * 0.12;',
  plant: '',
  diver: 'float k = smoothstep(0.05, 0.5, p.z); p.y += sin(ph + step(0.0, p.x) * 3.14) * k * 0.12 * am;',
  // The tail holds on, and the rest of the body moves gently with the water.
  // The next five move nothing but the body, so they go together with joints.
  // Up and down, as whales, seals and otters swim.
  heave: 'float k = smoothstep(-0.25, 0.55, p.z); p.y += sin(ph - p.z * 3.6) * k * k * 0.11 * am;',
  // A long body that waves along its whole length.
  eel: 'float k = 0.25 + 0.75 * smoothstep(-0.5, 0.4, p.z); p.x += sin(ph - p.z * 11.0) * k * 0.05 * (0.25 + am);',
  // Waves that run along the edge of a flat body.
  ripple:
    'float k = smoothstep(0.1, 0.45, abs(p.x)); p.y += sin(ph + p.z * 9.0) * k * 0.09 * am; p.x += sin(ph * 0.4 - p.z * 3.0) * smoothstep(0.1, 0.5, p.z) * 0.03;',
  // A strong tail behind a stiff body, as crocodiles and iguanas swim.
  sweep: 'float k = smoothstep(-0.05, 0.5, p.z); p.x += sin(ph - p.z * 5.0) * k * 0.09 * am;',
  // The fins along the sides ripple, the arms trail, and the body fills and empties.
  squid:
    'float a = smoothstep(0.08, 0.5, p.z); p.x += sin(ph * 0.7 - p.z * 8.0 + p.y * 16.0) * a * 0.03; p.y += cos(ph * 0.6 - p.z * 7.0 + p.x * 16.0) * a * 0.03; float s = smoothstep(0.06, 0.16, abs(p.x)) * (1.0 - a); p.y += sin(ph * 1.6 + p.z * 14.0) * s * 0.035 * (0.4 + am); p.xy *= 1.0 + 0.04 * sin(ph) * (1.0 - a);',
  hold: 'float k = smoothstep(-0.3, 0.5, p.y); p.z += sin(ph * 0.5) * k * k * 0.05; p.x += sin(ph * 0.37) * k * k * 0.05;',
};

/** Smooth noise from 0 to 1, fixed to the animal's body. */
const LUMPS = `float dot3(vec3 i) { return fract(sin(dot(i, vec3(12.9898, 78.233, 37.719))) * 43758.5453); }
  float lumps(vec3 q) { vec3 i = floor(q), f = fract(q); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(mix(dot3(i), dot3(i + vec3(1, 0, 0)), f.x), mix(dot3(i + vec3(0, 1, 0)), dot3(i + vec3(1, 1, 0)), f.x), f.y),
      mix(mix(dot3(i + vec3(0, 0, 1)), dot3(i + vec3(1, 0, 1)), f.x), mix(dot3(i + vec3(0, 1, 1)), dot3(i + vec3(1, 1, 1)), f.x), f.y), f.z); }\n`;

/** Turns one end of a model round a joint, such as a penguin's neck. */
export interface Bend {
  /** The axis that it turns round. For x, a point is [y, z], and for z it is [x, y]. */
  axis: 'x' | 'z';
  joint: [number, number];
  /** The way from the body to the part that turns. */
  towards: [number, number];
  /** How far before and after the joint the turn is spread. */
  soft: number;
  angle: number;
  /** The model is made standing up, and turns as it stops standing. Its pose is 1 when it stands. */
  standing?: boolean;
}

interface WetOptions {
  /** The skeleton of an animal with limbs. It moves first, and `motion` then bends the whole body. */
  joints?: Joint[];
  bend?: Bend;
  motion?: Motion;
  /** Extra vertex code for a species, given its pose from 0 to 1 as `po`. */
  pose?: string;
  /** Skin that takes the colour of what is around it, and rises into bumps. Each animal gives its own `aSkin`. */
  camouflage?: boolean;
  sway?: number;
  /** A Creature that is changing its level of detail dissolves, by the fourth value of `aMove`. See `Creatures`. */
  fades?: boolean;
  /** Shade and dust at the foot of a plant or coral, which starts at this height of the model. */
  foot?: number;
  /** Dissolves between two levels of detail, and out of the way of the camera. See `dissolve`. */
  /** Clear like glass: it shows mostly at its edges, with its organs inside. */
  glassy?: boolean;
  dissolve?: { from: number; to: number; bias: number; flat?: boolean; large?: boolean };
  glow?: number;
  /** Sea ice, with the breathing holes cut right through it. `pack` has fine snow, and glows blue from below. */
  ice?: boolean | 'pack';
  /** Lights the tips of the arms, which are at the back of the model. */
  tips?: string;
}

const f3 = (n: number) => n.toFixed(4);
const list = (type: string, name: string, v: string[]) =>
  `const ${type} ${name}[${v.length}] = ${type}[${v.length}](${v.join(', ')});\n`;
const v3 = (v: number[]) => `vec3(${v.map(f3).join(', ')})`;
/** The angle at a moment of the beat, from a table of even moments. */
const table = (keys: number[], turn: string) => {
  const n = keys.length;
  return `{ float k[${n}] = float[${n}](${keys.map(f3).join(', ')}); float t = fract(${turn} / 6.2831853) * ${f3(n)}; int i = int(t) % ${n}; a = mix(k[i], k[(i + 1) % ${n}], fract(t)); }`;
};
/** Vertex code for a skeleton. Each vertex follows one or two joints, and each joint its parents. `aMove.z` is 1 at rest. */
export function skeleton(joints: Joint[]) {
  const angle = joints
    .map(({ move: [amp, phase, bias, rest, freq], keys, rests }, i) => {
      const beat = `m.x * ${f3(freq)} + ${f3(phase)}`;
      const go = keys
        ? `${table(keys, beat)} a *= min(1.0, m.y * 1.6);`
        : `a = ${f3(bias)} + m.y * ${f3(amp)} * sin(${beat});`;
      const stay = rests ? table(rests, 'm.x') : `a = ${f3(rest)};`;
      return `if (j == ${i}) { ${go} float g = a; ${stay} return mix(g, a, clamp(m.z, 0.0, 1.0)); }`;
    })
    .join('\n');
  return `attribute vec3 _bone;
    ${list(
      'vec3',
      'jointAt',
      joints.map((j) => v3(j.at)),
    )}${list(
      'vec3',
      'jointAxis',
      joints.map((j) => v3(j.axis)),
    )}${list(
      'int',
      'jointUp',
      joints.map((j) => String(j.parent)),
    )}
    float jointAngle(int j, vec4 m) { float a = 0.0; ${angle} return 0.0; }
    vec3 jointTurn(vec3 v, float bone, vec4 m, float place) {
      int j = int(bone * 32.0 + 0.5) - 1;
      for (int n = 0; n < 6; n++) {
        if (j < 0) break;
        vec3 o = jointAt[j] * place; vec3 k = jointAxis[j]; float a = jointAngle(j, m); vec3 q = v - o;
        v = q * cos(a) + cross(k, q) * sin(a) + k * dot(k, q) * (1.0 - cos(a)) + o;
        j = jointUp[j] - 1;
      }
      return v;
    }
    vec3 jointed(vec3 v, vec4 m, float place) { return mix(jointTurn(v, _bone.x, m, place), jointTurn(v, _bone.y, m, place), _bone.z); }\n`;
}
/** The turn at a point, and how to make it, for a position or for the direction of a surface. */
function bending(b: Bend) {
  const at = b.axis === 'x' ? 'position.yz' : 'position.xy';
  const [i, j] = b.axis === 'x' ? ['y', 'z'] : ['x', 'y'];
  const joint = `vec2(${b.joint.map(f3).join(', ')})`;
  const turn = `float bt = ${f3(b.angle)} * smoothstep(${f3(-b.soft)}, ${f3(b.soft)}, dot(${at} - ${joint}, normalize(vec2(${b.towards.map(f3).join(', ')}))))${b.standing ? ' * (1.0 - clamp(aMove.z, 0.0, 1.0))' : ''};`;
  const apply = (v: string, from: string) =>
    `{ ${turn} vec2 bd = vec2(${v}.${i}, ${v}.${j}) - ${from}; ${v}.${i} = bd.x * cos(bt) - bd.y * sin(bt) + ${from}.x; ${v}.${j} = bd.x * sin(bt) + bd.y * cos(bt) + ${from}.y; }`;
  return { point: apply('transformed', joint), normal: apply('objectNormal', 'vec2(0.0)') };
}
/** The size, in metres, up to which a bigger thing keeps its detail further away. Sorting and drawing must agree on it. */
export const counted = (large?: boolean) => (large ? 12 : 3);
/** Changing between two levels of detail takes this much of the relative distance. */
export const blend = (at: number) => at * 0.22;
/** A plant closer to the camera than this, in metres, is not drawn, so nobody looks out from inside a coral. */
export const CLEAR = 0.95;
/** Further than anything is drawn. */
export const NEVER = 1e6;

/** Makes any standard material look as though it is under water. */
export function wet(m: THREE.Material, o: WetOptions = {}) {
  const motion = o.motion ?? 'none';
  const tips = o.tips ? new THREE.Color(o.tips) : null;
  const gone = o.dissolve;
  const joints = o.joints?.length ? o.joints : null;
  const animated = (motion !== 'none' && motion !== 'plant') || !!joints;
  const bend = o.bend && animated ? bending(o.bend) : null;
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, sea);
    s.vertexShader =
      `varying vec3 vSea;\nvarying float vPose;\nvarying float vTip;\nvarying float vFoot;\nvarying float vRel;\nvarying float vFade;\nuniform float uTime;\nuniform float uSway;\n${animated ? 'attribute vec4 aMove;\n' : ''}${o.camouflage ? `attribute vec4 aSkin;\nvarying vec4 vSkin;\nvarying vec3 vBody;\n${LUMPS}` : ''}${joints ? skeleton(joints) : ''}` +
      s.vertexShader
        .replace(
          '#include <beginnormal_vertex>',
          `#include <beginnormal_vertex>\n${joints ? 'objectNormal = jointed(objectNormal, aMove, 0.0);' : ''}${bend?.normal ?? ''}`,
        )
        .replace(
          '#include <begin_vertex>',
          `#include <begin_vertex>
          ${joints ? 'transformed = jointed(transformed, aMove, 1.0);' : ''}
          ${bend?.point ?? ''}
          vPose = 0.0;
          vTip = smoothstep(0.455, 0.49, position.z);
          vFoot = position.y;
          vRel = 0.0;
          vFade = ${o.fades && animated ? 'aMove.w' : '1.0'};
          ${
            o.camouflage
              ? `vSkin = aSkin; vBody = position;
                { float n = lumps(position * 34.0); transformed += normal * (n * n * n - 0.08) * mix(0.034, 0.012, smoothstep(0.12, 0.4, length(position.xz - vec2(0.0, 0.04)) - max(0.0, position.y) * 4.0)) * aSkin.w; }`
              : ''
          }
          ${
            gone
              ? `#ifdef USE_INSTANCING
                { vec3 away = instanceMatrix[3].xyz - cameraPosition; ${gone.flat ? 'away.y = 0.0;' : ''}
                vRel = length(away) * ${gone.bias.toFixed(3)} / clamp(length(instanceMatrix[1].xyz), 0.5, ${counted(gone.large).toFixed(1)}); }
                #endif`
              : ''
          }
          ${
            animated
              ? `{ vec3 p = transformed; float ph = aMove.x; float am = aMove.y; float po = aMove.z; vPose = po; ${MOVE[motion]} ${o.pose ?? ''} transformed = p; }`
              : ''
          }
          ${
            motion === 'plant'
              ? `{ vec3 b = vec3(0.0);
                #ifdef USE_INSTANCING
                b = instanceMatrix[3].xyz;
                #endif
                float h = max(0.0, ${(o.sway ?? 0) < 0 ? '0.5 - transformed.y' : 'transformed.y + 0.5'}); float w = h * h * ${Math.abs(o.sway ?? 0.12).toFixed(3)} * uSway;
                transformed.x += (sin(uTime * 0.8 + b.x * 0.35 + b.z * 0.2 + h * 2.0) + 0.4 * sin(uTime * 1.9 + b.z)) * w; transformed.z += cos(uTime * 0.7 + b.z * 0.4 + h * 1.6) * w * 0.7; }`
              : ''
          }`,
        )
        .replace(
          '#include <project_vertex>',
          `#include <project_vertex>
          { vec4 q = vec4(transformed, 1.0);
          #ifdef USE_INSTANCING
          q = instanceMatrix * q;
          #endif
          vSea = (modelMatrix * q).xyz; }`,
        );
    s.fragmentShader =
      `varying vec3 vSea;\nvarying float vPose;\nvarying float vTip;\nvarying float vFoot;\nvarying float vRel;\nvarying float vFade;\nuniform float uTime, uHaze, uCaustic, uUnder, uSense, uPing, uLamp;\nuniform vec3 uAbsorb, uWater, uAim;
      ${TONE}
      ${o.camouflage ? `varying vec4 vSkin;\nvarying vec3 vBody;\n${LUMPS}` : ''}
      ${o.ice ? 'uniform vec3 uHoles[3];' : ''}
      ${
        o.ice === 'pack'
          ? 'float iceHash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); } float iceNoise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(iceHash(i), iceHash(i + vec2(1.0, 0.0)), f.x), mix(iceHash(i + vec2(0.0, 1.0)), iceHash(i + vec2(1.0, 1.0)), f.x), f.y); }'
          : ''
      }
      float web(vec2 p) { float a = 1.0; for (int i = 0; i < 3; i++) { float f = float(i); p += vec2(sin(p.y * 1.3 + uTime * 0.7 + f), cos(p.x * 1.2 - uTime * 0.6 + f * 1.7)); a = min(a, abs(sin(p.x) + cos(p.y)) * 0.5); } return pow(1.0 - a, 9.0); }
      ` +
      s.fragmentShader
        .replace(
          '#include <lights_fragment_end>',
          // The lamp's light bounces off the seabed and the water, so the far side of an animal is dark and not black.
          `#include <lights_fragment_end>
          if (uLamp > 0.01) { vec3 to = vSea - cameraPosition; float d = length(to); reflectedLight.indirectDiffuse += diffuseColor.rgb * vec3(0.95, 1.0, 0.95) * uLamp * 0.1 * RECIPROCAL_PI * smoothstep(0.8, 0.95, dot(to / max(d, 0.001), uAim)) / pow(max(d, 1.5), 1.7); }
          if (vSea.y < 0.0 && uCaustic > 0.01) { vec3 up = inverseTransformDirection(normal, viewMatrix); float c = 1.5 * web(vSea.xz * 0.85) + 0.8 * web(vSea.xz * 0.47 + 7.0); reflectedLight.directDiffuse += diffuseColor.rgb * vec3(0.85, 1.0, 0.95) * c * uCaustic * smoothstep(0.05, 0.9, up.y) * exp(vSea.y * 0.075); }`,
        )
        .replace(
          '#include <map_fragment>',
          `${o.ice ? 'for (int i = 0; i < 3; i++) if (distance(vSea.xz, uHoles[i].xy) < uHoles[i].z) discard;' : ''}
          ${
            gone
              ? // The two levels use opposite halves of the same pattern, so together they always make one whole plant.
                `{ float grain = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
                 ${gone.from > 0 ? `if (grain >= smoothstep(${gone.from.toFixed(3)}, ${(gone.from + blend(gone.from)).toFixed(3)}, vRel)) discard;` : ''}
                 if (grain < smoothstep(${gone.to.toFixed(3)}, ${(gone.to + blend(gone.to)).toFixed(3)}, vRel)) discard;
                 if (grain >= smoothstep(${(CLEAR * 0.6).toFixed(3)}, ${CLEAR.toFixed(3)}, distance(vSea, cameraPosition))) discard; }`
              : ''
          }
          ${
            o.fades && animated
              ? // Above 0 it is arriving, and below 0 it is leaving through the other half of the pattern.
                `if (vFade < 0.999) { float grain = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
                 if (vFade >= 0.0 ? grain >= vFade : grain < 1.0 + vFade) discard; }`
              : ''
          }
          #include <map_fragment>
          ${
            o.foot === undefined
              ? ''
              : `diffuseColor.rgb *= mix(vec3(0.42, 0.4, 0.36), vec3(1.0), smoothstep(${o.foot.toFixed(3)}, ${(o.foot + 0.42).toFixed(3)}, vFoot));`
          }
          ${
            o.ice === 'pack'
              ? `{ float grain = iceNoise(vSea.xz * 2.3) * 0.5 + iceNoise(vSea.xz * 9.0) * 0.3 + iceNoise(vSea.xz * 31.0) * 0.2;
                 diffuseColor.rgb *= 0.84 + 0.3 * grain; }`
              : ''
          }
          ${
            o.camouflage
              ? `{ float grain = lumps(vBody * 17.0) * 0.5 + lumps(vBody * 46.0) * 0.5; float own = dot(diffuseColor.rgb, vec3(0.33));
                 diffuseColor.rgb = mix(diffuseColor.rgb, vSkin.rgb * (0.25 + 1.5 * grain) * (0.75 + 1.1 * own), vSkin.w * 0.94 * (1.0 - smoothstep(0.42, 0.55, diffuseColor.r - diffuseColor.b))); }`
              : ''
          }`,
        )
        .replace(
          '#include <normal_fragment_maps>',
          `#include <normal_fragment_maps>
          ${
            o.glassy
              ? // Glass shows at its edges, and what is inside it is not clear.
                `{ float edge = 1.0 - abs(dot(normalize(vViewPosition), normal)); float organ = 1.0 - smoothstep(0.1, 0.34, dot(diffuseColor.rgb, vec3(0.33)));
                 diffuseColor.a = mix(diffuseColor.a, 1.0, max(edge * edge * 0.7, organ)); }`
              : ''
          }`,
        )
        .replace(
          '#include <emissivemap_fragment>',
          `#include <emissivemap_fragment>
          ${
            o.ice === 'pack'
              ? // Daylight comes through the ice, more where it is thin, and less where algae grow.
                `if (vSea.y < 0.0) { float thin = iceNoise(vSea.xz * 0.22) * 0.6 + iceNoise(vSea.xz * 0.9) * 0.4;
                 float under = smoothstep(0.2, -0.7, inverseTransformDirection(normal, viewMatrix).y);
                 totalEmissiveRadiance += diffuseColor.rgb * uWater * (0.5 + 2.6 * thin * thin) * (0.35 + 0.65 * under); }`
              : ''
          }
          ${o.glow ? `totalEmissiveRadiance *= ${o.glow.toFixed(2)} * (0.75 + 0.25 * sin(uTime * 0.9));` : ''}
          ${tips ? `totalEmissiveRadiance += vec3(${[tips.r, tips.g, tips.b].map((x) => x.toFixed(3)).join(', ')}) * vTip * 1.6 * (0.7 + 0.3 * sin(uTime * 0.8));` : ''}`,
        )
        .replace(
          '#include <tonemapping_fragment>',
          `{ float d = distance(vSea, cameraPosition);
          if (uUnder < 0.5) { float t = cameraPosition.y / max(0.001, cameraPosition.y - vSea.y); d = vSea.y < 0.0 ? d * (1.0 - clamp(t, 0.0, 1.0)) : 0.0; }
          else if (vSea.y > 0.0) { d *= clamp(-cameraPosition.y / max(0.001, vSea.y - cameraPosition.y), 0.0, 1.0); }
          gl_FragColor.rgb = gl_FragColor.rgb * exp(-uAbsorb * d) + tone(uWater, normalize(vSea - cameraPosition)) * (1.0 - exp(-uHaze * d));
          if (uSense > 1.5) { float ring = smoothstep(3.0, 0.0, abs(d - uPing * 22.0)) + 0.35 * exp(-uPing * 0.5) * step(d, uPing * 22.0); float l = dot(gl_FragColor.rgb, vec3(0.33)); gl_FragColor.rgb = vec3(0.01, 0.03, 0.05) + vec3(0.35, 0.95, 1.0) * ring * (0.25 + l * 2.0); }
          }
          #include <tonemapping_fragment>`,
        );
  };
  m.customProgramCacheKey = () =>
    `wet-${motion}-${o.pose ?? ''}-${o.camouflage ? 1 : 0}-${o.sway ?? 0}-${o.glow ?? 0}-${o.ice ?? ''}-${o.tips ?? ''}-${o.fades ? 'f' : ''}${o.glassy ? 'g' : ''}-${o.foot ?? ''}-${gone ? [gone.from, gone.to, gone.bias, gone.flat ? 1 : 0, gone.large ? 1 : 0].join('_') : ''}-${o.bend ? JSON.stringify(o.bend) : ''}${joints ? JSON.stringify(joints) : ''}`;
  return m;
}
