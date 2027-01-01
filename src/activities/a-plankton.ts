/** Plankton, drawn from their real shapes. Each one is drawn one unit long, and scaled by the caller. */
type G = CanvasRenderingContext2D;
export type Plankton =
  | 'cell'
  | 'cocco'
  | 'round'
  | 'chain'
  | 'glow'
  | 'horn'
  | 'vase'
  | 'glass'
  | 'foram'
  | 'butterfly'
  | 'copepod'
  | 'arrow'
  | 'krill';
const TAU = Math.PI * 2;
const dot = (g: G, x: number, y: number, r: number) => {
  g.beginPath();
  g.arc(x, y, r, 0, TAU);
  g.fill();
};
const line = (g: G, ...p: number[]) => {
  g.beginPath();
  g.moveTo(p[0], p[1]);
  for (let i = 2; i < p.length; i += 2) g.lineTo(p[i], p[i + 1]);
  g.stroke();
};
const shade = (g: G, x: number, y: number, r: number, light: string, dark: string) => {
  const f = g.createRadialGradient(x - r * 0.3, y - r * 0.3, r * 0.05, x, y, r);
  f.addColorStop(0, light);
  f.addColorStop(1, dark);
  return f;
};

const DRAW: Record<Plankton, (g: G, t: number) => void> = {
  // Prochlorococcus: a tiny cell with folded green layers inside its edge.
  cell(g) {
    g.fillStyle = shade(g, 0, 0, 0.5, '#d6f2c4', '#6fae62');
    g.beginPath();
    g.ellipse(0, 0, 0.5, 0.4, 0, 0, TAU);
    g.fill();
    g.strokeStyle = '#2f7236';
    g.lineWidth = 0.022;
    for (const k of [0.96, 0.84, 0.72]) {
      g.beginPath();
      g.ellipse(0, 0, 0.5 * k, 0.4 * k, 0, 0, TAU);
      g.stroke();
    }
    g.fillStyle = '#3b6d57';
    for (const [x, y] of [
      [-0.12, -0.05],
      [0.1, 0.08],
      [0.05, -0.12],
    ])
      dot(g, x, y, 0.05);
  },
  // Coccolithophore: a ball covered in overlapping chalk plates, each like a wheel.
  cocco(g) {
    g.fillStyle = shade(g, 0, 0, 0.46, '#eef4f1', '#8ba7a5');
    dot(g, 0, 0, 0.42);
    const plate = (x: number, y: number, a: number, flat: number) => {
      g.save();
      g.translate(x, y);
      g.rotate(a);
      g.scale(1, flat);
      g.fillStyle = '#fbfdfb';
      g.strokeStyle = '#6d8a8a';
      g.lineWidth = 0.009;
      dot(g, 0, 0, 0.145);
      g.stroke();
      for (let i = 0; i < 18; i++) {
        const b = (i / 18) * TAU;
        line(g, Math.cos(b) * 0.065, Math.sin(b) * 0.065, Math.cos(b) * 0.14, Math.sin(b) * 0.14);
      }
      g.fillStyle = '#a9c0bd';
      dot(g, 0, 0, 0.06);
      g.restore();
    };
    for (let i = 0; i < 11; i++) {
      const a = (i / 11) * TAU;
      plate(Math.cos(a) * 0.36, Math.sin(a) * 0.36, a + Math.PI / 2, 0.55);
    }
    for (let i = 0; i < 6; i++) {
      const a = (i / 6) * TAU + 0.3;
      plate(Math.cos(a) * 0.2, Math.sin(a) * 0.2, a + Math.PI / 2, 0.85);
    }
    plate(0, 0, 0, 1);
  },
  // A centric diatom: a round glass box with rays of tiny holes and golden-brown grains inside.
  round(g) {
    g.fillStyle = shade(g, 0, 0, 0.5, 'rgba(255,246,214,.95)', 'rgba(214,186,104,.9)');
    dot(g, 0, 0, 0.5);
    g.strokeStyle = '#7b6121';
    g.lineWidth = 0.022;
    g.beginPath();
    g.arc(0, 0, 0.488, 0, TAU);
    g.arc(0, 0, 0.44, 0, TAU);
    g.stroke();
    g.fillStyle = 'rgba(166,104,20,.75)';
    for (let i = 0; i < 16; i++) {
      const a = i * 2.4;
      const r = 0.08 + 0.022 * i;
      g.beginPath();
      g.ellipse(Math.cos(a) * r, Math.sin(a) * r, 0.052, 0.035, a, 0, TAU);
      g.fill();
    }
    g.fillStyle = 'rgba(92,70,20,.75)';
    for (let r = 1; r < 9; r++)
      for (let i = 0; i < r * 6; i++) {
        const a = (i / (r * 6)) * TAU;
        dot(g, Math.cos(a) * r * 0.05, Math.sin(a) * r * 0.05, 0.0085);
      }
    g.strokeStyle = 'rgba(123,97,33,.8)';
    g.lineWidth = 0.008;
    for (let i = 0; i < 60; i++) {
      const a = (i / 60) * TAU;
      line(g, Math.cos(a) * 0.44, Math.sin(a) * 0.44, Math.cos(a) * 0.485, Math.sin(a) * 0.485);
    }
  },
  // Chaetoceros: box-shaped diatoms joined in a row, with long curved spines.
  chain(g) {
    const n = 7;
    const wide = 0.86 / n;
    g.strokeStyle = '#6b5a22';
    g.lineWidth = 0.007;
    for (let i = 0; i <= n; i++) {
      const x = -0.43 + i * wide;
      const lean = (i - n / 2) * 0.045;
      for (const s of [-1, 1]) {
        g.beginPath();
        g.moveTo(x, s * 0.05);
        g.quadraticCurveTo(x + lean * 0.3, s * 0.2, x + lean * 2, s * 0.36);
        g.stroke();
      }
    }
    for (let i = 0; i < n; i++) {
      const x = -0.43 + i * wide;
      const f = g.createLinearGradient(0, -0.06, 0, 0.06);
      f.addColorStop(0, '#fbf0c2');
      f.addColorStop(1, '#d3ae52');
      g.fillStyle = f;
      g.beginPath();
      g.moveTo(x + 0.004, -0.062);
      g.quadraticCurveTo(x + wide / 2, -0.045, x + wide - 0.004, -0.062);
      g.lineTo(x + wide - 0.004, 0.062);
      g.quadraticCurveTo(x + wide / 2, 0.045, x + 0.004, 0.062);
      g.closePath();
      g.fill();
      g.stroke();
      g.fillStyle = '#a56a12';
      g.beginPath();
      g.ellipse(x + wide * 0.38, 0.004, 0.022, 0.032, 0.3, 0, TAU);
      g.ellipse(x + wide * 0.68, -0.006, 0.018, 0.028, -0.3, 0, TAU);
      g.fill();
    }
  },
  // Noctiluca, the sea sparkle: a clear ball with a dent, thin threads inside and one short tentacle.
  glow(g, t) {
    g.fillStyle = shade(g, 0, 0, 0.44, 'rgba(240,250,255,.85)', 'rgba(150,196,214,.75)');
    g.strokeStyle = '#4b7f92';
    g.lineWidth = 0.014;
    g.beginPath();
    g.moveTo(0.02, -0.34);
    g.bezierCurveTo(0.3, -0.52, 0.5, -0.14, 0.42, 0.12);
    g.bezierCurveTo(0.34, 0.46, -0.34, 0.46, -0.42, 0.12);
    g.bezierCurveTo(-0.5, -0.14, -0.26, -0.52, 0.02, -0.34);
    g.fill();
    g.stroke();
    g.strokeStyle = 'rgba(75,127,146,.6)';
    g.lineWidth = 0.007;
    for (let i = 0; i < 15; i++) {
      const a = 0.25 + (i / 14) * (Math.PI - 0.5);
      const x = Math.cos(a) * 0.4;
      const y = Math.sin(a) * 0.34;
      line(g, 0, -0.2, x * 0.55, y * 0.5 - 0.06, x * 0.92, y * 0.9);
      line(g, x * 0.55, y * 0.5 - 0.06, x * 0.78, y * 0.98);
    }
    g.fillStyle = '#c98a5a';
    dot(g, 0, -0.2, 0.055);
    g.fillStyle = '#7da24a';
    dot(g, 0.12, 0.05, 0.035);
    dot(g, -0.14, 0.1, 0.028);
    g.strokeStyle = '#5f93a6';
    g.lineWidth = 0.034;
    g.lineCap = 'round';
    g.beginPath();
    g.moveTo(0.02, -0.32);
    g.quadraticCurveTo(0.12, -0.46, 0.24 + Math.sin(t) * 0.04, -0.46 + Math.cos(t) * 0.03);
    g.stroke();
  },
  // Tripos: an armoured cell with one long horn in front and two curved horns behind.
  horn(g, t) {
    g.save();
    g.rotate(Math.sin(t * 0.7) * 0.04);
    g.fillStyle = shade(g, 0, 0.12, 0.3, '#f7dfa6', '#a86a24');
    g.strokeStyle = '#5d3710';
    g.lineWidth = 0.011;
    g.beginPath();
    g.moveTo(-0.012, -0.5);
    g.lineTo(0.012, -0.5);
    g.lineTo(0.03, -0.12);
    g.quadraticCurveTo(0.11, -0.05, 0.125, 0.06);
    g.quadraticCurveTo(0.14, 0.2, 0.26, 0.14);
    g.quadraticCurveTo(0.34, 0.05, 0.36, -0.2);
    g.lineTo(0.385, -0.2);
    g.quadraticCurveTo(0.39, 0.13, 0.27, 0.24);
    g.quadraticCurveTo(0.14, 0.34, 0.03, 0.22);
    g.quadraticCurveTo(-0.02, 0.2, -0.05, 0.24);
    g.quadraticCurveTo(-0.2, 0.36, -0.3, 0.2);
    g.quadraticCurveTo(-0.38, 0.08, -0.36, -0.12);
    g.lineTo(-0.335, -0.12);
    g.quadraticCurveTo(-0.3, 0.08, -0.23, 0.14);
    g.quadraticCurveTo(-0.14, 0.2, -0.125, 0.06);
    g.quadraticCurveTo(-0.11, -0.05, -0.03, -0.12);
    g.closePath();
    g.fill();
    g.stroke();
    g.lineWidth = 0.02;
    line(g, -0.125, 0.05, 0.125, 0.05);
    g.lineWidth = 0.008;
    line(g, -0.125, 0.075, 0.125, 0.075);
    g.fillStyle = 'rgba(94,54,12,.55)';
    for (let i = 0; i < 9; i++) dot(g, -0.07 + (i % 3) * 0.07, -0.02 + Math.floor(i / 3) * 0.075, 0.018);
    // The whip-like thread that pushes it along.
    g.beginPath();
    for (let i = 0; i <= 14; i++) g.lineTo(Math.sin(i * 0.9 - t * 5) * 0.012 * (i / 6), 0.2 + i * 0.02);
    g.stroke();
    g.restore();
  },
  // A tintinnid: a clear vase with an animal inside that waves a crown of hairs.
  vase(g, t) {
    g.strokeStyle = '#33697b';
    g.lineWidth = 0.012;
    for (let i = 0; i < 15; i++) {
      const x = -0.15 + (i / 14) * 0.3;
      const lean = (i / 14 - 0.5) * 0.28 + Math.sin(t * 6 + i) * 0.025;
      line(g, x * 0.8, -0.27, x + lean * 0.6, -0.42, x + lean, -0.49);
    }
    g.fillStyle = shade(g, 0, -0.05, 0.3, '#d9e8b4', '#8a9c4f');
    g.beginPath();
    g.moveTo(-0.14, -0.27);
    g.quadraticCurveTo(0, -0.33, 0.14, -0.27);
    g.quadraticCurveTo(0.11, 0.1, 0.02, 0.24);
    g.quadraticCurveTo(-0.11, 0.1, -0.14, -0.27);
    g.fill();
    g.fillStyle = '#6f7f36';
    dot(g, 0.02, -0.08, 0.036);
    dot(g, -0.04, 0.04, 0.028);
    g.fillStyle = 'rgba(214,232,236,.42)';
    g.strokeStyle = '#4f7f8e';
    g.lineWidth = 0.014;
    g.beginPath();
    g.moveTo(-0.2, -0.27);
    g.lineTo(-0.165, -0.23);
    g.quadraticCurveTo(-0.17, 0.18, -0.02, 0.36);
    g.lineTo(0, 0.49);
    g.lineTo(0.02, 0.36);
    g.quadraticCurveTo(0.17, 0.18, 0.165, -0.23);
    g.lineTo(0.2, -0.27);
    g.closePath();
    g.fill();
    g.stroke();
    g.lineWidth = 0.007;
    for (let i = 0; i < 5; i++) line(g, -0.165, -0.2 + i * 0.05, 0.165, -0.2 + i * 0.05);
  },
  // A radiolarian: a round lattice of glass, a smaller one inside, and long needles.
  glass(g) {
    g.strokeStyle = '#5a7f8a';
    g.lineWidth = 0.016;
    for (let i = 0; i < 12; i++) {
      const a = (i / 12) * TAU + 0.13;
      line(g, Math.cos(a) * 0.28, Math.sin(a) * 0.28, Math.cos(a) * 0.5, Math.sin(a) * 0.5);
    }
    g.fillStyle = shade(g, 0, 0, 0.32, 'rgba(255,255,255,.95)', 'rgba(170,205,212,.9)');
    dot(g, 0, 0, 0.32);
    g.fillStyle = 'rgba(196,106,72,.75)';
    dot(g, 0, 0, 0.12);
    g.strokeStyle = '#3e6b78';
    g.lineWidth = 0.012;
    // A honeycomb of holes, which are flatter towards the edge of the ball.
    for (let r = 0; r < 4; r++)
      for (let i = 0; i < Math.max(1, r * 6); i++) {
        const a = (i / Math.max(1, r * 6)) * TAU;
        const d = Math.sin((r / 3.5) * (Math.PI / 2)) * 0.29;
        g.beginPath();
        g.ellipse(Math.cos(a) * d, Math.sin(a) * d, 0.045 * Math.cos((r / 4) * 1.35), 0.045, a, 0, TAU);
        g.stroke();
      }
    g.beginPath();
    g.arc(0, 0, 0.32, 0, TAU);
    g.stroke();
  },
  // A planktonic foraminiferan: bubble-shaped rooms in a spiral, with fine spines.
  foram(g) {
    const rooms = [
      [0.02, 0.04, 0.09],
      [-0.09, 0.0, 0.105],
      [-0.03, -0.12, 0.12],
      [0.12, -0.09, 0.14],
      [0.16, 0.1, 0.16],
      [-0.02, 0.18, 0.17],
    ];
    g.strokeStyle = 'rgba(120,96,70,.6)';
    g.lineWidth = 0.005;
    for (let i = 0; i < 46; i++) {
      const a = (i / 46) * TAU;
      const r = 0.42 + 0.08 * Math.abs(Math.sin(i * 7.3));
      line(g, Math.cos(a) * 0.2 + 0.03, Math.sin(a) * 0.2 + 0.03, Math.cos(a) * r, Math.sin(a) * r);
    }
    for (const [x, y, r] of [...rooms].reverse()) {
      g.fillStyle = shade(g, x, y, r, '#fffaf0', '#cdae86');
      dot(g, x, y, r);
      g.strokeStyle = '#8b6c47';
      g.lineWidth = 0.009;
      g.stroke();
      g.fillStyle = 'rgba(120,88,52,.55)';
      for (let i = 0; i < 12; i++) {
        const a = i * 2.4;
        const d = r * 0.8 * Math.sqrt(i / 12);
        dot(g, x + Math.cos(a) * d, y + Math.sin(a) * d, 0.0075);
      }
    }
  },
  // A young sea butterfly: a coiled shell and two wings.
  butterfly(g, t) {
    const flap = Math.sin(t * 4) * 0.35;
    for (const s of [-1, 1]) {
      g.save();
      g.translate(0.02, -0.1);
      g.rotate(s * (0.95 + flap));
      const f = g.createLinearGradient(0, 0, 0, -0.42);
      f.addColorStop(0, 'rgba(190,120,150,.95)');
      f.addColorStop(1, 'rgba(236,206,224,.8)');
      g.fillStyle = f;
      g.strokeStyle = '#8c4a69';
      g.lineWidth = 0.009;
      g.beginPath();
      g.moveTo(-0.04, 0);
      g.bezierCurveTo(-0.17, -0.2, -0.15, -0.4, 0.02, -0.4);
      g.bezierCurveTo(0.17, -0.38, 0.12, -0.18, 0.05, 0);
      g.fill();
      g.stroke();
      g.restore();
    }
    g.fillStyle = shade(g, -0.02, 0.17, 0.28, '#ffffff', '#a8c6cf');
    g.strokeStyle = '#4b7482';
    g.lineWidth = 0.013;
    dot(g, 0, 0.17, 0.25);
    g.stroke();
    g.beginPath();
    for (let i = 0; i <= 60; i++) {
      const a = (i / 60) * TAU * 2.3;
      const r = 0.25 * 0.42 ** (a / TAU);
      g.lineTo(Math.cos(a - 0.4) * r, 0.17 + Math.sin(a - 0.4) * r);
    }
    g.stroke();
  },
  // A copepod: a teardrop body, one red eye and long antennae held out to the sides.
  copepod(g, t) {
    const row = Math.sin(t * 9) * 0.1;
    g.strokeStyle = '#8a4b2a';
    g.lineCap = 'round';
    for (const s of [-1, 1]) {
      g.lineWidth = 0.013;
      g.beginPath();
      g.moveTo(-0.36, s * 0.03);
      g.quadraticCurveTo(-0.4, s * 0.24, -0.2, s * (0.46 + row * 0.1));
      g.stroke();
      g.lineWidth = 0.005;
      for (let i = 1; i < 11; i++) {
        const k = i / 11;
        const x = (1 - k) ** 2 * -0.36 + 2 * k * (1 - k) * -0.4 + k * k * -0.2;
        const y = s * ((1 - k) ** 2 * 0.03 + 2 * k * (1 - k) * 0.24 + k * k * 0.46);
        line(g, x, y, x - 0.045, y + s * 0.014);
      }
      g.lineWidth = 0.011;
      for (let i = 0; i < 4; i++) line(g, -0.22 + i * 0.08, s * 0.1, -0.17 + i * 0.08 + row, s * 0.19);
    }
    const f = g.createLinearGradient(-0.42, 0, 0.2, 0);
    f.addColorStop(0, '#ffdcb8');
    f.addColorStop(1, '#e58d57');
    g.fillStyle = f;
    g.lineWidth = 0.01;
    g.beginPath();
    g.moveTo(-0.43, 0);
    g.bezierCurveTo(-0.38, -0.17, -0.1, -0.16, 0.13, -0.06);
    g.lineTo(0.13, 0.06);
    g.bezierCurveTo(-0.1, 0.16, -0.38, 0.17, -0.43, 0);
    g.fill();
    g.stroke();
    g.strokeStyle = 'rgba(138,75,42,.6)';
    for (const [x, h] of [
      [-0.16, 0.13],
      [-0.08, 0.115],
      [0, 0.095],
      [0.07, 0.075],
    ]) {
      g.beginPath();
      g.moveTo(x, -h);
      g.quadraticCurveTo(x + 0.025, 0, x, h);
      g.stroke();
    }
    g.strokeStyle = '#8a4b2a';
    g.fillStyle = '#eda06f';
    for (let i = 0; i < 4; i++) {
      g.beginPath();
      g.roundRect(0.13 + i * 0.052, -0.034 + i * 0.004, 0.05, 0.068 - i * 0.008, 0.012);
      g.fill();
      g.stroke();
    }
    g.lineWidth = 0.007;
    for (const s of [-1, 1])
      for (let i = 0; i < 4; i++) line(g, 0.34, s * 0.014, 0.47 - i * 0.018, s * (0.02 + i * 0.028));
    g.fillStyle = 'rgba(120,150,60,.55)';
    g.beginPath();
    g.ellipse(-0.12, 0, 0.15, 0.03, 0, 0, TAU);
    g.fill();
    g.fillStyle = '#b51d1d';
    dot(g, -0.37, 0, 0.022);
  },
  // An arrow worm: clear and dart-shaped, with side fins, a tail fin and hooks beside the mouth.
  arrow(g, t) {
    g.save();
    g.rotate(Math.sin(t * 2) * 0.03);
    g.fillStyle = 'rgba(214,236,240,.7)';
    g.strokeStyle = '#5b8792';
    g.lineWidth = 0.007;
    for (const s of [-1, 1])
      for (const [x, l, h] of [
        [-0.06, 0.15, 0.055],
        [0.14, 0.17, 0.065],
      ]) {
        g.beginPath();
        g.moveTo(x, s * 0.025);
        g.quadraticCurveTo(x + l * 0.6, s * h * 1.5, x + l, s * 0.02);
        g.fill();
        g.stroke();
      }
    g.beginPath();
    g.moveTo(0.38, 0);
    g.lineTo(0.5, -0.065);
    g.quadraticCurveTo(0.47, 0, 0.5, 0.065);
    g.closePath();
    g.fill();
    g.stroke();
    const f = g.createLinearGradient(0, -0.04, 0, 0.04);
    f.addColorStop(0, '#f6fcfd');
    f.addColorStop(1, '#a9cbd3');
    g.fillStyle = f;
    g.beginPath();
    g.moveTo(-0.45, 0);
    g.bezierCurveTo(-0.44, -0.045, -0.36, -0.03, -0.34, -0.024);
    g.bezierCurveTo(-0.1, -0.045, 0.2, -0.035, 0.42, 0);
    g.bezierCurveTo(0.2, 0.035, -0.1, 0.045, -0.34, 0.024);
    g.bezierCurveTo(-0.36, 0.03, -0.44, 0.045, -0.45, 0);
    g.fill();
    g.stroke();
    line(g, -0.36, 0, 0.3, 0);
    g.strokeStyle = '#8a4b2a';
    g.lineWidth = 0.006;
    for (const s of [-1, 1])
      for (let i = 0; i < 4; i++) {
        g.beginPath();
        g.moveTo(-0.4 + i * 0.012, s * 0.03);
        g.quadraticCurveTo(-0.46, s * 0.05, -0.49 + i * 0.01, s * 0.022);
        g.stroke();
      }
    g.fillStyle = '#1c2a30';
    dot(g, -0.4, -0.014, 0.008);
    dot(g, -0.4, 0.014, 0.008);
    g.restore();
  },
  // A krill, side on: a shell over the front, a jointed tail, legs like feathers and a black eye.
  krill(g, t) {
    g.lineCap = 'round';
    g.strokeStyle = '#b4533f';
    g.lineWidth = 0.009;
    for (let i = 0; i < 6; i++) {
      const x = -0.27 + i * 0.05;
      line(g, x, 0.05, x - 0.03, 0.14, x - 0.07 + Math.sin(t * 3 + i) * 0.012, 0.21);
    }
    for (let i = 0; i < 5; i++) {
      const x = 0.0 + i * 0.065;
      line(g, x, 0.05, x + 0.02 + Math.sin(t * 7 - i * 0.9) * 0.03, 0.13);
    }
    line(g, -0.38, -0.02, -0.5, -0.1);
    line(g, -0.38, 0, -0.5, 0.02);
    const f = g.createLinearGradient(0, -0.09, 0, 0.08);
    f.addColorStop(0, '#ee9076');
    f.addColorStop(1, '#ffe3d6');
    g.fillStyle = f;
    for (let i = 5; i >= 0; i--) {
      g.beginPath();
      g.ellipse(0.0 + i * 0.062, -0.012 + i * i * 0.0022, 0.05, 0.062 - i * 0.006, 0.06 * i, 0, TAU);
      g.fill();
      g.stroke();
    }
    g.beginPath();
    g.moveTo(0.34, 0.03);
    g.lineTo(0.5, 0.02);
    g.lineTo(0.49, 0.1);
    g.closePath();
    g.fill();
    g.stroke();
    g.beginPath();
    g.moveTo(-0.42, -0.03);
    g.bezierCurveTo(-0.3, -0.1, -0.1, -0.1, 0, -0.06);
    g.lineTo(0, 0.05);
    g.bezierCurveTo(-0.12, 0.09, -0.32, 0.08, -0.38, 0.02);
    g.closePath();
    g.fill();
    g.stroke();
    g.fillStyle = 'rgba(96,130,50,.65)';
    g.beginPath();
    g.ellipse(-0.22, -0.01, 0.06, 0.028, 0, 0, TAU);
    g.fill();
    g.fillStyle = '#10181c';
    dot(g, -0.37, -0.025, 0.03);
    g.fillStyle = '#fff';
    dot(g, -0.38, -0.035, 0.008);
  },
};
export function plankton(g: G, id: Plankton, x: number, y: number, size: number, t = 0, turn = 0) {
  g.save();
  g.translate(x, y);
  g.rotate(turn);
  g.scale(size, size);
  g.lineJoin = 'round';
  DRAW[id](g, t);
  g.restore();
}
