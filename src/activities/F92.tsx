import { useState } from 'react';
import { Cards, Line, blob, fill, wave, type Note, type Text } from './c-shared';
import { Button, Drawing, Good, Icon, ReadButton, Say, type ActivityProps } from './kit';
import { say } from '../content';
import { play } from '../audio/sound';

interface Step extends Note {
  id: string;
  place: string;
}
interface Item {
  id: string;
  name: Text;
  steps: Step[];
  stops: { id: string; reply: Text }[];
  act: Note;
}
type G = CanvasRenderingContext2D;
/** Where each place is in the drawing. */
const AT: Record<string, [number, number]> = {
  home: [96, 118],
  toilet: [70, 188],
  washer: [138, 188],
  shop: [232, 176],
  park: [330, 178],
  drain: [282, 236],
  pipe: [236, 306],
  river: [446, 238],
  beach: [552, 262],
  sea: [648, 306],
};
function litter(g: G, id: string, x: number, y: number, k: number) {
  g.save();
  g.translate(x, y);
  g.scale(k, k);
  g.rotate(0.25);
  g.strokeStyle = '#0c2b38';
  g.lineWidth = 2;
  if (id === 'wipe') {
    g.fillStyle = '#fff';
    g.beginPath();
    g.moveTo(-20, -12);
    g.quadraticCurveTo(-6, -18, 6, -12);
    g.quadraticCurveTo(16, -8, 20, -13);
    g.lineTo(17, 14);
    g.quadraticCurveTo(4, 8, -6, 14);
    g.lineTo(-18, 12);
    g.closePath();
    g.fill();
    g.stroke();
  } else if (id === 'bud') {
    g.fillStyle = '#4aa3d8';
    g.fillRect(-18, -2, 36, 4);
    for (const s of [-1, 1]) {
      blob(g, s * 20, 0, 7, 5, '#fff');
      g.stroke();
    }
  } else if (id === 'bag') {
    g.fillStyle = '#f7f3e4';
    g.beginPath();
    g.moveTo(-15, 18);
    g.lineTo(-13, -8);
    g.lineTo(-9, -20);
    g.lineTo(-5, -8);
    g.lineTo(5, -8);
    g.lineTo(9, -20);
    g.lineTo(13, -8);
    g.lineTo(15, 18);
    g.closePath();
    g.fill();
    g.stroke();
    blob(g, 0, 6, 6, 6, '#c2571a');
  } else {
    g.strokeStyle = '#b63d20';
    g.lineWidth = 3;
    g.beginPath();
    g.moveTo(-18, 6);
    g.bezierCurveTo(-8, -18, 4, 18, 18, -8);
    g.stroke();
  }
  g.restore();
}
function town(g: G, s: number, w: number, h: number) {
  fill(g, 0, 0, w, h, '#cbe7ef', '#f2f3e2');
  blob(g, 640, 60, 26, 26, '#ffd76a');
  for (let i = 0; i < 3; i++)
    blob(g, 210 + i * 170 + Math.sin(s * 0.1 + i) * 10, 46 + (i % 2) * 22, 46, 13, '#fff');
  // Hills, then ground that slopes down to the sea.
  g.fillStyle = '#b6d3a0';
  g.beginPath();
  g.moveTo(0, 150);
  g.quadraticCurveTo(180, 70, 380, 170);
  g.quadraticCurveTo(480, 200, 560, 250);
  g.lineTo(560, h);
  g.lineTo(0, h);
  g.fill();
  wave(g, 262, w, h, 4, s * 0.6, '#3d9ab3', 46);
  wave(g, 292, w, h, 4, s * 0.5 + 1, '#1f7590', 60);
  g.fillStyle = '#8aa86f';
  g.beginPath();
  g.moveTo(0, 214);
  g.lineTo(380, 214);
  g.quadraticCurveTo(470, 226, 520, 250);
  g.lineTo(600, 292);
  g.lineTo(620, h);
  g.lineTo(0, h);
  g.fill();
  g.fillStyle = '#e4cf98';
  g.beginPath();
  g.moveTo(492, 238);
  g.quadraticCurveTo(560, 262, 612, 300);
  g.lineTo(640, h);
  g.lineTo(540, h);
  g.fill();
  g.fillStyle = '#7a6248';
  g.fillRect(0, 262, 500, h - 262);
  g.beginPath();
  g.moveTo(500, 262);
  g.lineTo(560, h);
  g.lineTo(500, h);
  g.fill();
  // The river runs over the top of the land and out to sea.
  g.strokeStyle = '#4aa7c4';
  g.lineWidth = 17;
  g.lineCap = 'round';
  g.beginPath();
  g.moveTo(392, 186);
  g.bezierCurveTo(430, 210, 420, 236, 470, 240);
  g.bezierCurveTo(530, 246, 560, 280, 620, 300);
  g.stroke();
  // Pipes from the house, the shop and the street.
  const pipe = (c: string, l: number) => {
    g.strokeStyle = c;
    g.lineWidth = l;
    g.beginPath();
    g.moveTo(70, 214);
    g.lineTo(70, 306);
    g.lineTo(420, 306);
    g.lineTo(446, 250);
    g.moveTo(138, 214);
    g.lineTo(138, 306);
    g.moveTo(282, 236);
    g.lineTo(282, 306);
    g.stroke();
  };
  pipe('#3c4c52', 19);
  pipe('#8fa6ad', 11);
  // House, cut open to show the bathroom and the washing machine.
  g.fillStyle = '#c8553a';
  g.beginPath();
  g.moveTo(22, 118);
  g.lineTo(104, 62);
  g.lineTo(186, 118);
  g.fill();
  g.fillStyle = '#f6ead0';
  g.fillRect(34, 116, 140, 98);
  g.strokeStyle = '#8a6a4a';
  g.lineWidth = 4;
  g.strokeRect(34, 116, 140, 98);
  g.beginPath();
  g.moveTo(104, 146);
  g.lineTo(104, 214);
  g.moveTo(34, 146);
  g.lineTo(174, 146);
  g.stroke();
  g.fillStyle = '#fff';
  g.strokeStyle = '#5b6b73';
  g.lineWidth = 2.5;
  g.beginPath();
  g.roundRect(48, 158, 13, 26, 3);
  g.roundRect(52, 184, 34, 11, 6);
  g.roundRect(60, 194, 16, 18, 3);
  g.fill();
  g.stroke();
  g.beginPath();
  g.roundRect(118, 166, 42, 46, 4);
  g.fill();
  g.stroke();
  blob(g, 139, 192, 14, 14, '#9fd0e0');
  g.stroke();
  // Shop.
  g.fillStyle = '#e9dcc0';
  g.fillRect(202, 152, 62, 62);
  for (let i = 0; i < 5; i++) {
    g.fillStyle = i % 2 ? '#fff' : '#2d6da3';
    g.fillRect(198 + i * 14, 146, 14, 16);
  }
  g.fillStyle = '#6e8f9c';
  g.fillRect(210, 172, 24, 26);
  g.fillStyle = '#8a5a2b';
  g.fillRect(242, 172, 16, 42);
  // Park: a tree, a rug and a full bin.
  g.fillStyle = '#7b5431';
  g.fillRect(356, 176, 8, 38);
  blob(g, 360, 160, 27, 27, '#4e8a4a');
  g.fillStyle = '#d9534a';
  g.beginPath();
  g.moveTo(300, 214);
  g.lineTo(336, 214);
  g.lineTo(328, 204);
  g.lineTo(308, 204);
  g.fill();
  g.fillStyle = '#2f5d50';
  g.fillRect(338, 190, 14, 24);
  g.fillStyle = '#22333b';
  g.fillRect(268, 212, 28, 6);
}

export default function F92({ data, finish }: ActivityProps) {
  const d = data as unknown as {
    items: Item[];
    places: Record<string, Text>;
  } & Record<'choose' | 'before' | 'try' | 'stop' | 'any' | 'act' | 'other' | 'map', Text>;
  const [id, setId] = useState<string | null>(null);
  const [at, setAt] = useState(0);
  const [wrong, setWrong] = useState<string[]>([]);
  const [stop, setStop] = useState<string | null>(null);
  const [did, setDid] = useState<string[]>([]);
  const it = d.items.find((x) => x.id === id);
  const pick = (x: string | null) => {
    setId(x);
    setAt(0);
    setWrong([]);
    setStop(null);
  };
  if (!it)
    return (
      <>
        <h3>
          <Say text={d.choose} />
        </h3>
        <Cards
          items={d.items}
          value={null}
          set={pick}
          label={d.choose}
          seen={did}
          picture={(x) => (
            <Drawing width={120} height={90} label="" draw={(g) => litter(g, x.id, 60, 45, 1.7)} />
          )}
        />
      </>
    );
  const next = it.steps[at + 1];
  const others = Object.keys(d.places).filter((p) => !it.steps.some((s) => s.place === p));
  const options = next
    ? [next.place, others[at % others.length], others[(at + 3) % others.length]].sort()
    : [];
  const far = it.stops.find((x) => x.id === stop);
  return (
    <>
      <Drawing
        height={350}
        label={say(d.map)}
        draw={(g, s, w, h) => {
          town(g, s, w, h);
          const seen = it.steps.slice(0, at + 1).map((x) => AT[x.place]);
          g.setLineDash([9, 8]);
          g.lineWidth = 5;
          g.strokeStyle = '#b63d20';
          g.beginPath();
          seen.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y)));
          g.stroke();
          g.setLineDash([]);
          seen.forEach(([x, y], i) => {
            blob(g, x, y, 17, 17, '#0c2b38');
            blob(g, x, y, 14, 14, it.steps[i].id === stop ? '#1f6b3b' : '#fbf6ea');
            g.fillStyle = it.steps[i].id === stop ? '#fff' : '#0c2b38';
            g.font = '700 17px Atkinson, sans-serif';
            g.textAlign = 'center';
            g.fillText(it.steps[i].id === stop ? '✓' : String(i + 1), x, y + 6);
          });
          const [x, y] = seen.at(-1)!;
          litter(g, it.id, x + 2, y - 36 + Math.sin(s * 1.5) * 4, 1);
        }}
      />
      <ol className="c-path" aria-live="polite">
        {it.steps.slice(0, at + 1).map((s) => (
          <li key={s.id}>
            <b>
              <Say text={d.places[s.place]} />
            </b>
            <Line note={s} />
          </li>
        ))}
      </ol>
      {next ? (
        <>
          <p className="lead">
            <Say text={d.before} /> <ReadButton small text={d.before} />
          </p>
          <ul className="options">
            {options.map((p) => (
              <li key={p}>
                <button
                  type="button"
                  disabled={wrong.includes(p)}
                  onClick={() => {
                    if (p !== next.place) {
                      play('hint');
                      setWrong([...wrong, p]);
                      return;
                    }
                    play('right');
                    setWrong([]);
                    setAt(at + 1);
                  }}
                >
                  <Say text={d.places[p]} />
                </button>
              </li>
            ))}
          </ul>
          <p aria-live="polite">{wrong.length > 0 && <Say text={d.try} />}</p>
        </>
      ) : (
        <>
          <p className="lead">
            <Say text={d.stop} /> <ReadButton small text={[d.stop, d.any]} />
          </p>
          <p>
            <Say text={d.any} />
          </p>
          <ul className="options">
            {it.steps.map((s) => (
              <li key={s.id}>
                <button
                  type="button"
                  aria-pressed={stop === s.id}
                  className={stop === s.id ? 'right' : ''}
                  onClick={() => {
                    setStop(s.id);
                    play('right');
                    setDid([...new Set([...did, it.id])]);
                    finish();
                  }}
                >
                  <Say text={d.places[s.place]} /> {stop === s.id && <Icon name="tick" />}
                </button>
              </li>
            ))}
          </ul>
          {far && (
            <Good>
              <p>
                <Say text={far.reply} /> <ReadButton small text={far.reply} />
              </p>
              <h3>
                <Say text={d.act} />
              </h3>
              <Line note={it.act} />
            </Good>
          )}
          <Button onClick={() => pick(null)}>
            <Say text={d.other} />
          </Button>
        </>
      )}
    </>
  );
}
