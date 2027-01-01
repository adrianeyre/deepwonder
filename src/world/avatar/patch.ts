import * as THREE from 'three';
import { BADGES } from '../../game/progress';

const BACK = { discovery: '#0d5f7a', learning: '#7a3f8f', conservation: '#2f7a44' } as const;
/** One simple picture for each Badge, on a 24 by 24 grid. */
const PICTURES: Record<string, string> = {
  'first-scan': 'M4 9V5h4M16 5h4v4M20 15v4h-4M8 19H4v-4M7 12q5-6 10 0q-5 6-10 0Z',
  'ten-scans': 'M3 12q6-7 12 0q-6 7-12 0ZM14 12l6-5v10Z',
  'fifty-scans': 'M3 8q4-4 8 0q-4 4-8 0ZM10 8l4-3v6ZM9 16q4-4 8 0q-4 4-8 0ZM16 16l5-3v6Z',
  'reef-guide': 'M12 21V4M12 14L6 8M12 11l6-6M6 8V4M12 17l6-5M18 12V9',
  'polar-guide': 'M12 2v20M3.4 7l17.2 10M20.6 7L3.4 17M9 3.5l3 3l3-3M9 20.5l3-3l3 3',
  'deep-guide': 'M5 12a7 6 0 0 1 14 0ZM7 13l-1 8M10.500 13v8M13.500 13v8M17 13l1 8',
  'patient-watcher': 'M6 3h12M6 21h12M7 3q0 6 5 9q-5 3-5 9M17 3q0 6-5 9q5 3 5 9',
  'world-traveller': 'M12 3a9 9 0 1 0 .01 0ZM3 12h18M12 3q-7 9 0 18M12 3q7 9 0 18',
  'both-ways': 'M12 3v18M12 3L8 7M12 3l4 4M12 21l-4-4M12 21l4-4',
  photographer: 'M3 7h5l2-3h4l2 3h5v12H3ZM12 9a4 4 0 1 0 .01 0Z',
  'first-quiz': 'M8 8a4 4 0 1 1 6 3.500q-2 1-2 3.500M12 19v.6',
  'ten-quizzes': 'M4 12l5 6L20 5',
  signaller: 'M8 12V5M11 12V3M14 12V4M17 12V7M8 12l-3-3M8 12q0 9 5 9q4 0 4-9',
  'word-collector': 'M3 5q5-2 9 1q4-3 9-1v14q-5-2-9 1q-4-3-9-1ZM12 6v14',
  'curious-mind': 'M10 3a7 7 0 1 0 .01 0ZM15 15l6 6',
  'boat-scientist': 'M9 3h6M10 3v6L4 20h16L14 9V3M7 15h10',
  'first-clean-up': 'M5 7h14l-1.500 14h-11ZM3 7h18M9 7V4h6v3',
  'clean-site': 'M3 9q3-4 6 0t6 0t6 0M3 15q3-4 6 0t6 0t6 0',
  'litter-expert': 'M12 21q-9-6-6-16q12 0 13 6q0 7-7 10ZM12 21q0-7 3-11',
};
const made = new Map<string, THREE.CanvasTexture>();

/** A Badge as a round, embroidered patch. */
export function patchFor(badge: string): THREE.CanvasTexture | null {
  const b = BADGES.find((x) => x.id === badge);
  if (!b || typeof document === 'undefined') return null;
  let t = made.get(badge);
  if (t) return t;
  const c = document.createElement('canvas');
  c.width = c.height = 512;
  const g = c.getContext('2d')!;
  // Threads are laid side by side, a little lighter and darker in turn.
  const threads = (angle: number, dark: string, light: string) => {
    g.save();
    g.translate(256, 256);
    g.rotate(angle);
    for (let i = -380; i < 380; i += 6) {
      g.fillStyle = i % 12 ? dark : light;
      g.fillRect(-380, i, 760, 3);
    }
    g.restore();
  };
  g.fillStyle = BACK[b.kind];
  g.fillRect(0, 0, 512, 512);
  threads(0.5, 'rgba(0,0,0,.18)', 'rgba(255,255,255,.12)');
  const drawing = document.createElement('canvas');
  drawing.width = drawing.height = 512;
  const d = drawing.getContext('2d')!;
  d.translate(256 - 12 * 12.5, 256 - 12 * 12.5);
  d.scale(12.5, 12.5);
  d.lineWidth = 2.1;
  d.lineJoin = d.lineCap = 'round';
  d.strokeStyle = '#f7ecc8';
  d.stroke(new Path2D(PICTURES[badge] ?? PICTURES['ten-quizzes']));
  d.setTransform(1, 0, 0, 1, 0, 0);
  d.globalCompositeOperation = 'source-atop';
  d.strokeStyle = 'rgba(120,80,20,.35)';
  d.lineWidth = 2;
  for (let i = -512; i < 512; i += 7) {
    d.beginPath();
    d.moveTo(i, 0);
    d.lineTo(i + 512, 512);
    d.stroke();
  }
  g.shadowColor = 'rgba(0,0,0,.55)';
  g.shadowBlur = 8;
  g.shadowOffsetY = 3;
  g.drawImage(drawing, 0, 0);
  g.shadowColor = 'transparent';
  t = new THREE.CanvasTexture(c);
  t.flipY = false;
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  made.set(badge, t);
  return t;
}
export const PATCHES = Object.keys(PICTURES);
