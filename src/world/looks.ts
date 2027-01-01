import type { Backdrop } from '../sim/creatures';
import type { Bend, Motion } from './wet';
import { EVERY_LIFE } from '../content/life';

interface Look {
  motion: Motion;
  pose?: string;
  camouflage?: boolean;
  glow?: number;
  /** The colour of light organs at the tips of the arms. */
  tips?: string;
  /** Replaces the colours of a borrowed model, but keeps its surface. */
  colour?: string;
  /** Where its own light shines from, on a model that is 1 long and faces -z, and how wide the glow round it is. */
  lights?: { at: [number, number, number][]; size: number };
  /** Clear skin, which lets this much of the light through, from 0 to 1. */
  clear?: number;
  /** Lives in a swarm, with this many more drawn as small pictures round each animal. */
  crowd?: number;
  /** Models that share another species' shape. */
  model?: string;
  /** A joint that the model turns at. */
  bend?: Bend;
  /** How far its feet are below its middle when it stands, as a part of its length. */
  feet?: number;
  /** Where the plant that it holds passes its tail: to the side and in front, as parts of its height. */
  grip?: [number, number];
  /** Wing or tail beats each second at normal speed. */
  beat?: number;
}
const GAPE = 'float j = smoothstep(-0.2, -0.45, p.z) * step(p.y, 0.0); p.y -= j * po * 0.07;';
const groups: [Motion, string, number][] = [
  [
    'whale',
    'bottlenose-dolphin orca humpback-whale sperm-whale common-dolphin brydes-whale narwhal beluga bowhead-whale amazon-river-dolphin blue-whale west-indian-manatee amazonian-manatee',
    0.35,
  ],
  ['wings', 'manta-ray southern-stingray marbled-ray', 0.3],
  ['turtle', 'green-turtle archelon', 0.35],
  ['paddles', 'elasmosaur', 0.3],
  ['tail', 'mosasaur', 0.45],
  [
    'penguin',
    'emperor-penguin adelie-penguin african-penguin galapagos-penguin atlantic-puffin cape-gannet',
    1.6,
  ],
  ['seal', 'weddell-seal leopard-seal baikal-seal marine-iguana', 0.6],
  ['arms', 'giant-squid vampire-squid', 0.5],
  ['octopus', 'octopus', 0.5],
  ['jelly', 'lions-mane-jellyfish', 0.35],
  ['crawl', 'common-prawn vent-shrimp hadal-prawn cave-shrimp krill king-crab remipede', 1.2],
  ['sway', 'beadlet-anemone vent-anemone', 0.4],
  ['hold', 'seahorse', 0.5],
  ['none', 'giant-clam common-starfish purple-sea-urchin vent-mussel ammonite', 0],
];
/** The colours that a Creature with camouflage takes on, for each kind of seabed. */
export const BACKDROPS = {
  sand: ['#b9a684', '#a8977a'],
  coral: ['#7d5a45', '#8c7a52', '#6b5a55'],
  seagrass: ['#6d7440', '#7d7a4c'],
} satisfies Record<Backdrop, string[]>;
export const LOOKS: Record<string, Look> = {};
for (const [motion, ids, beat] of groups) for (const id of ids.split(' ')) LOOKS[id] = { motion, beat };
Object.assign(LOOKS['octopus'], { camouflage: true });
// Both penguins are modelled as they stand, looking ahead. To swim, they straighten the neck.
Object.assign(LOOKS['emperor-penguin'], {
  bend: { axis: 'x', joint: [0.02, -0.39], towards: [-1, -1], soft: 0.09, angle: 1.15, standing: true },
  feet: 0.5,
});
Object.assign(LOOKS['adelie-penguin'], {
  bend: { axis: 'x', joint: [0.037, -0.42], towards: [-1, -1], soft: 0.09, angle: 1.25, standing: true },
  feet: 0.42,
});
// The curl of its tail lies level, so that it goes round an upright stem.
Object.assign(LOOKS['seahorse'], {
  bend: { axis: 'z', joint: [0.068, -0.31], towards: [0, -1], soft: 0.05, angle: Math.PI / 2 },
  grip: [0.158, -0.003],
});
Object.assign(LOOKS['manta-ray'], {
  // The head fins are rolled up while it swims. To feed, it unrolls them and drops its lower lip.
  pose: 'float h = smoothstep(-0.285, -0.31, p.z) * (1.0 - po); p.y = mix(p.y, -0.014 + (p.y + 0.026) * 0.38, h); p.x = mix(p.x, sign(p.x) * 0.044 + (p.x - sign(p.x) * 0.044) * 0.8, h); float j = smoothstep(-0.18, -0.265, p.z) * smoothstep(-0.31, -0.285, p.z) * smoothstep(0.11, 0.06, abs(p.x)) * smoothstep(0.004, -0.008, p.y); p.y -= j * po * 0.042;',
});
Object.assign(LOOKS['humpback-whale'], { pose: GAPE });
Object.assign(LOOKS['blue-whale'], { pose: GAPE });
// The arms and their web turn inside out over the body. The bell is the same as in tools/models/species.py, so
// that the dark inside, with its soft spines, ends up on the outside.
Object.assign(LOOKS['vampire-squid'], {
  tips: '#7ab8ff',
  pose: `float c = clamp((p.z - 0.04) / 0.46, 0.0, 1.0); float w = smoothstep(0.0, 0.12, c) * po; float rr = max(0.001, length(p.xy));
    float bell = 0.115 + 0.15 * sin(c * 2.1); float over = (max(2.0 * bell - rr, 0.01) + 0.06 * smoothstep(0.0, 0.3, c)) * (1.0 - 0.72 * smoothstep(0.62, 1.0, c));
    p.xy *= mix(1.0, over / rr, w); p.z = mix(p.z, 0.04 - c * 0.5, w); if (w > 0.5) vNormal = -vNormal;`,
});
Object.assign(LOOKS['krill'], { clear: 0.22, crowd: 40 });
Object.assign(LOOKS['beadlet-anemone'], {
  pose: 'float c = max(0.0, p.y + 0.1); p.y -= c * po * 0.75; p.xz *= 1.0 - po * 0.35 * smoothstep(-0.1, 0.3, p.y);',
});
LOOKS['giant-clam'] = {
  motion: 'hold',
  beat: 0,
  pose: 'p.x *= 1.0 - 0.42 * po * smoothstep(-0.1, 0.3, p.y);',
};
LOOKS['gulper-eel'] = {
  motion: 'whip',
  beat: 0.45,
  glow: 2.6,
  // The lower jaw swings down about its hinge, far behind the eyes, and the loose skin between the jaws fills out.
  // The place of the hinge comes from HINGE in tools/models/species.py.
  pose: `float f = -p.z - 0.2642; float u = p.y + 0.0236;
    if (f > 0.0) { float r = length(vec2(f, u)); float a = atan(u, f); float low = clamp((0.115 - a) / 0.058, 0.0, 1.0); float start = smoothstep(0.0, 0.05, f); a += low * start * 0.06 * (1.0 - po); start *= po;
    a += min(0.0, a - 0.052) * 0.8 * start + mix(0.28, -1.2, low) * start;
    p.z = -0.2642 - cos(a) * r; p.y = -0.0236 + sin(a) * r; p.x *= 1.0 + low * start * 0.7; }`,
  lights: { at: [[0, 0.006, 0.492]], size: 0.05 },
};
LOOKS['lanternfish'] = {
  motion: 'fish',
  beat: 1.6,
  glow: 3,
  lights: {
    at: [
      [0, -0.09, -0.2],
      [0, -0.075, 0.02],
      [0, -0.045, 0.24],
    ],
    size: 0.12,
  },
};
LOOKS['dumbo-octopus'] = {
  motion: 'ears',
  beat: 0.4,
  // At rest it sits upright on the seabed, with its arms and web spread out round it.
  pose: `{ float c = cos(po * 0.96); float s = sin(po * 0.96); p.yz = vec2(p.y * c - p.z * s, p.y * s + p.z * c); float o = smoothstep(0.45, 1.0, q); p.xz *= 1.0 + po * o * 1.15; p.y += po * (o * 0.3 - 0.1); }`,
};
// The float only rocks. The tentacles trail in slow waves that grow towards their ends. The water line is 1.5 above the middle.
LOOKS['portuguese-man-o-war'] = {
  motion: 'none',
  beat: 0.3,
  clear: 0.35,
  pose: 'float t = clamp((1.4 - p.y) / 4.0, 0.0, 1.0); p.x += (sin(ph * 0.7 + p.y * 2.6) * 0.16 + sin(ph * 1.3 + p.y * 5.0 + p.z * 4.0) * 0.05) * sqrt(t) * step(p.y, 1.4); p.z += cos(ph * 0.5 + p.y * 2.1) * t * 0.22; p.y += (sin(ph * 0.9 + p.z * 5.0) * 0.07 + po * 0.35) * t; p.x += sin(ph * 0.6) * 0.04 * max(0.0, p.y - 1.4);',
};
// It lies on its back. The edge of the bell lifts and sinks again and again, which pushes water over its frilly arms.
LOOKS['upside-down-jellyfish'] = {
  motion: 'none',
  beat: 0.5,
  pose: 'float r = length(p.xz); float k = smoothstep(0.24, 0.55, r); float s = pow(0.5 + 0.5 * sin(ph), 2.0); float bell = smoothstep(0.02, -0.02, p.y); p.y += k * s * 0.07; p.xz *= 1.0 - k * s * 0.09 * mix(0.5, 1.0, bell); p.xz += vec2(sin(ph * 0.6 + p.z * 9.0), cos(ph * 0.5 + p.x * 9.0)) * 0.012 * (1.0 - bell);',
};
LOOKS['giant-isopod'] = {
  motion: 'crawl',
  beat: 1.2,
  // It lowers its head to eat, and its body rocks a little.
  pose: 'float j = smoothstep(0.1, -0.5, p.z); p.y -= j * po * (0.045 + 0.02 * sin(ph * 2.0));',
};
// Sculpted with joints, so only the body is bent here.
for (const id of ['ringed-seal', 'grey-seal']) LOOKS[id] = { motion: 'sweep', beat: 0.8 };
for (const id of ['california-sea-lion', 'galapagos-sea-lion']) LOOKS[id] = { motion: 'none', beat: 0.6 };
LOOKS['walrus'] = { motion: 'sweep', beat: 0.6 };
for (const id of ['brown-crab', 'shore-crab', 'vent-crab', 'sargassum-crab'])
  LOOKS[id] = { motion: 'none', beat: 1.2 };
LOOKS['giant-otter'] = LOOKS['sea-otter'] = { motion: 'heave', beat: 0.8 };
LOOKS['hadal-sea-cucumber'] = { motion: 'none', beat: 0.25 };
for (const id of ['baikal-amphipod', 'hadal-amphipod']) LOOKS[id] = { motion: 'none', beat: 1.2 };
LOOKS['hermit-crab'] = { motion: 'none', beat: 1.2 };
for (const id of ['queen-conch', 'vent-snail']) LOOKS[id] = { motion: 'none', beat: 0.25 };
LOOKS['marine-iguana'] = { motion: 'none', beat: 0.6 };
LOOKS['king-angelfish'] = { motion: 'sweep', beat: 0.9 };
LOOKS['loggerhead-turtle'] = { motion: 'none', beat: 0.35 };
// Both are modelled with the mouth wide open. Until they feed, the lower jaw comes up to the upper one: `g` is how far apart
// the jaws are at each place, and `d` how far a point is below the upper jaw.
LOOKS['whale-shark'] = {
  motion: 'fish',
  beat: 0.5,
  pose: 'float g = 0.055 * smoothstep(-0.2, -0.47, p.z) * (1.0 - po); float d = -0.0205 - p.y; if (d > 0.0) p.y = -0.0205 - max(d * (1.0 - g / 0.057), d - g);',
};
LOOKS['basking-shark'] = {
  motion: 'fish',
  beat: 0.6,
  pose: 'float g = 0.112 * smoothstep(-0.18, -0.39, p.z) * (1.0 - po); float d = -0.022 - p.y; if (d > 0.0) { p.y = -0.022 - max(d * (1.0 - g / 0.117), d - g); p.z -= 0.035 * (g / 0.112) * smoothstep(0.0, 0.1, d); p.x *= 1.0 - 1.4 * g; }',
};
LOOKS['white-marlin'] = { motion: 'fish', beat: 0.8 };
LOOKS['anglerfish'] = { motion: 'fish', beat: 0.5, glow: 2 };
Object.assign(LOOKS, {
  cuttlefish: { motion: 'none', beat: 0.8 },
  'garden-eel': { motion: 'fish', beat: 0.5 },
  'white-spotted-pufferfish': { motion: 'fish', beat: 1.6 },
  'mantis-shrimp': { motion: 'crawl', beat: 0.8 },
  'snapping-shrimp': { motion: 'crawl', beat: 0.6 },
  hagfish: { motion: 'fish', beat: 0.8 },
  jellyfish: { motion: 'jelly', beat: 0.35 },
  gull: { motion: 'wings', beat: 0.5 },
  // Partners of a Creature. They have no page of their own.
  'host-anemone': { motion: 'sway', beat: 0.3 },
  'cloak-anemone': { motion: 'sway', beat: 0.3, model: 'beadlet-anemone', colour: '#b89a78' },
  'shrimp-goby': { motion: 'fish', beat: 0.7 },
});
/** A bird that drops into the sea folds its wings back along its body. */
const FOLD =
  'float w = abs(p.x) - 0.055; if (w > 0.0) { float a = po * 1.5; p.x = sign(p.x) * (0.055 + w * cos(a)); p.z += w * sin(a) * 0.42; p.y *= 1.0 - 0.6 * po; }';
for (const l of EVERY_LIFE)
  if (l.kind === 'animal') {
    const dives = l.behaviour.style === 'fly' && l.behaviour.special?.includes('plunge');
    LOOKS[l.id] = dives && !l.look.pose ? { ...l.look, pose: FOLD } : l.look;
  }
export const look = (id: string): Look => LOOKS[id] ?? { motion: 'fish', beat: 1.3 };
/** Creatures that make their own light, and its colour. */
export const GLOWS: Record<string, string> = {
  anglerfish: '#ffd27a',
  lanternfish: '#7fdcff',
  'gulper-eel': '#ff7a9a',
  'vampire-squid': '#7ab8ff',
};
for (const l of EVERY_LIFE) if (l.kind === 'animal' && l.look.shines) GLOWS[l.id] = l.look.shines;
