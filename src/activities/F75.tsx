import { useRef, useState } from 'react';
import { say } from '../content';
import { plankton, type Plankton } from './a-plankton';
import { Found, Lead, clamp, noise, num, tag, words, type Words } from './a-shared';
import {
  Button,
  Choice,
  Drawing,
  Fact,
  Good,
  ReadButton,
  Say,
  type ActivityProps,
  type Note,
  type Text,
} from './kit';

interface Kind {
  id: Plankton;
  /** Real length in millimetres. */
  mm: number;
  x: number;
  y: number;
  turn: number;
  name: Text;
  clue: Text;
  info: Text;
  source: string;
}
interface Data extends Words {
  lead: Text;
  crowd: Note;
  kinds: Kind[];
}
/** Width of the round view, in millimetres, at each magnification. */
const FIELDS = [4, 1, 0.12, 0.004];
const BARS = [1, 0.2, 0.02, 0.001];
const R = 205;
const CX = 230;
const CY = 220;

export default function F75({ data, finish }: ActivityProps) {
  const d = data as Data;
  const w = words(d);
  const [at, setAt] = useState({ x: 0, y: 0, z: 0 });
  const [pick, setPick] = useState<Kind | null>(null);
  const [named, setNamed] = useState<Plankton[]>([]);
  const [tried, setTried] = useState<number[]>([]);
  const [compare, setCompare] = useState<Plankton>('copepod');
  const drag = useRef<{ x: number; y: number; moved: number } | null>(null);
  const field = FIELDS[at.z];
  const scale = (R * 2) / field;
  const size = (mm: number) =>
    mm < 0.1 ? w('um', { n: num(mm * 1000, mm < 0.005 ? 1 : 0) }) : w('mm', { n: num(mm, mm < 1 ? 2 : 1) });
  const inView = d.kinds.filter((k) => Math.hypot(k.x - at.x, k.y - at.y) < field / 2 && k.mm * scale > 5);
  const move = (dx: number, dy: number) =>
    setAt((p) => ({ ...p, x: clamp(p.x + dx * field, -1.7, 1.7), y: clamp(p.y + dy * field, -1.4, 1.4) }));
  const choose = (k: Kind) => {
    setPick(k);
    setTried([]);
  };
  const best = (k: Kind) => {
    // The closest view that still shows the whole animal.
    let z = 0;
    FIELDS.forEach((f, i) => {
      if (k.mm < f * 0.72) z = i;
    });
    return z;
  };
  const next = () => {
    const k = d.kinds.find((q) => !named.includes(q.id));
    if (!k) return;
    setAt({ x: k.x, y: k.y, z: best(k) });
    choose(k);
  };
  const known = pick && named.includes(pick.id);
  const options = pick
    ? [0, 1, 2]
        .map((i) => d.kinds[(d.kinds.indexOf(pick) + i * 4) % d.kinds.length])
        .sort((a, b) => a.id.localeCompare(b.id))
    : [];
  const wide = Math.max(1, named.length);
  return (
    <>
      <Lead text={d.lead} />
      <div style={{ maxWidth: 560 }}>
        <Drawing
          label={w('pic', { n: inView.length, f: size(field) })}
          width={460}
          height={440}
          onPoint={(x, y, phase) => {
            if (phase === 'down') drag.current = { x, y, moved: 0 };
            const g = drag.current;
            if (!g) return;
            if (phase === 'move') {
              const dx = x - g.x;
              const dy = y - g.y;
              g.moved += Math.hypot(dx, dy);
              drag.current = { x, y, moved: g.moved };
              if (g.moved > 6) move(-dx / (2 * R), -dy / (2 * R));
            }
            if (phase === 'up') {
              drag.current = null;
              if (g.moved > 6) return;
              const px = at.x + (x - CX) / scale;
              const py = at.y + (y - CY) / scale;
              const hit = d.kinds
                .filter((k) => Math.hypot(k.x - px, k.y - py) < Math.max(k.mm / 2, 24 / scale))
                .sort((a, b) => a.mm - b.mm)[0];
              if (hit) choose(hit);
            }
          }}
          draw={(g, t, W, H) => {
            g.fillStyle = '#12232b';
            g.fillRect(0, 0, W, H);
            g.save();
            g.beginPath();
            g.arc(CX, CY, R, 0, Math.PI * 2);
            g.clip();
            const f = g.createRadialGradient(CX, CY, 20, CX, CY, R);
            f.addColorStop(0, '#fbfef9');
            f.addColorStop(0.75, '#dcedea');
            f.addColorStop(1, '#9fbfbf');
            g.fillStyle = f;
            g.fillRect(0, 0, W, H);
            // Dust and bacteria, which drift past at every magnification.
            g.fillStyle = 'rgba(80,110,100,.28)';
            for (let i = 0; i < 70; i++) {
              const px =
                ((((noise(i) - at.x / field) * 1.4 + Math.sin(t * 0.1 + i) * 0.01) % 1.4) + 1.4) % 1.4;
              const py = ((((noise(i + 90) - at.y / field) * 1.4 + t * 0.002) % 1.4) + 1.4) % 1.4;
              g.beginPath();
              g.arc(
                CX - R * 1.4 + px * 2 * R,
                CY - R * 1.4 + py * 2 * R,
                1 + noise(i + 5) * 2,
                0,
                Math.PI * 2,
              );
              g.fill();
            }
            for (const k of d.kinds) {
              const px = CX + (k.x - at.x) * scale;
              const py = CY + (k.y - at.y) * scale;
              const s = k.mm * scale;
              if (Math.abs(px - CX) > R + s || Math.abs(py - CY) > R + s || s > 6000) continue;
              if (s > 4) plankton(g, k.id, px, py, s, t, k.turn + Math.sin(t * 0.3 + k.x) * 0.06);
              else {
                g.fillStyle = '#28523c';
                g.beginPath();
                g.arc(px, py, 1.6, 0, Math.PI * 2);
                g.fill();
              }
              if (pick?.id === k.id || named.includes(k.id)) {
                g.strokeStyle = pick?.id === k.id ? '#b63d20' : '#1f6b3b';
                g.lineWidth = 2.5;
                g.setLineDash(pick?.id === k.id ? [8, 6] : []);
                g.beginPath();
                g.arc(px, py, Math.max(14, s * 0.56), 0, Math.PI * 2);
                g.stroke();
                g.setLineDash([]);
              }
              if (named.includes(k.id))
                tag(g, say(k.name), px, py + Math.max(26, s * 0.56 + 14), { size: 13 });
            }
            g.restore();
            g.strokeStyle = '#050c10';
            g.lineWidth = 14;
            g.beginPath();
            g.arc(CX, CY, R + 6, 0, Math.PI * 2);
            g.stroke();
            const bar = BARS[at.z] * scale;
            g.fillStyle = 'rgba(251,246,234,.94)';
            g.beginPath();
            g.roundRect(CX - bar / 2 - 12, 374, bar + 24, 44, 8);
            g.fill();
            g.fillStyle = '#0c2b38';
            g.fillRect(CX - bar / 2, 382, bar, 5);
            g.fillRect(CX - bar / 2, 378, 3, 13);
            g.fillRect(CX + bar / 2 - 3, 378, 3, 13);
            tag(g, size(BARS[at.z]), CX, 404, { size: 15 });
          }}
        />
        <Choice
          label={w('zoom')}
          value={at.z}
          set={(z) => setAt({ ...at, z })}
          options={FIELDS.map((_, i) => ({ value: i, label: w(`z${i}`) }))}
        />
        <div className="row wrap">
          {(
            [
              ['left', -0.25, 0],
              ['right', 0.25, 0],
              ['up', 0, -0.25],
              ['down', 0, 0.25],
            ] as const
          ).map(([k, x, y]) => (
            <Button key={k} onClick={() => move(x, y)}>
              {w(k)}
            </Button>
          ))}
          {named.length < d.kinds.length && (
            <Button kind="main" onClick={next}>
              {w('find')}
            </Button>
          )}
        </div>
      </div>
      <p className="a-small">{w('um2')}</p>
      <p>
        <b>{w('found', { n: named.length, all: d.kinds.length })}</b>
      </p>
      <div aria-live="polite">
        {pick && !known && (
          <div className="note">
            <p>
              <b>{w('what')}</b> <Say text={pick.clue} /> <ReadButton small text={pick.clue} />
            </p>
            <ul className="a-picks">
              {options.map((o) => {
                const i = d.kinds.indexOf(o);
                return (
                  <li key={o.id}>
                    <button
                      type="button"
                      disabled={tried.includes(i)}
                      onClick={() => {
                        if (o.id !== pick.id) return setTried([...tried, i]);
                        setNamed([...named, pick.id]);
                        setCompare(pick.id);
                        if (named.length === 7) finish();
                      }}
                    >
                      <Say text={o.name} />
                    </button>
                  </li>
                );
              })}
            </ul>
            {tried.map((i) => (
              <p key={i}>
                <b>
                  <Say text={d.kinds[i].name} />:
                </b>{' '}
                <Say text={d.kinds[i].clue} />
              </p>
            ))}
          </div>
        )}
        {pick && known && (
          <Good>
            <b>
              <Say text={pick.name} />. {w('size', { s: size(pick.mm) })}
            </b>
            <Fact note={{ text: pick.info, source: pick.source, fact: true }} />
          </Good>
        )}
      </div>
      {named.length > 1 && (
        <>
          <h3>{w('chart')}</h3>
          <Drawing
            label={w('chartPic')}
            width={Math.max(720, wide * 100)}
            height={200}
            draw={(g, t, W) => {
              const cell = W / wide;
              const px = 90 / d.kinds.find((k) => k.id === compare)!.mm;
              g.fillStyle = '#e6f2f0';
              g.fillRect(0, 0, W, 200);
              d.kinds
                .filter((k) => named.includes(k.id))
                .forEach((k, i) => {
                  g.save();
                  g.beginPath();
                  g.rect(i * cell + 2, 2, cell - 4, 196);
                  g.clip();
                  g.fillStyle = i % 2 ? '#dcebe9' : '#f2f8f7';
                  g.fillRect(i * cell, 0, cell, 200);
                  const s = k.mm * px;
                  if (s > 3)
                    plankton(g, k.id, i * cell + cell / 2, 84, Math.min(s, 9000), t, s > cell ? 0 : k.turn);
                  else {
                    g.fillStyle = '#0c2b38';
                    g.beginPath();
                    g.arc(i * cell + cell / 2, 84, Math.max(0.8, s / 2), 0, Math.PI * 2);
                    g.fill();
                  }
                  g.restore();
                  tag(g, size(k.mm), i * cell + cell / 2, 180, { size: 13 });
                });
            }}
          />
          <Choice
            label={w('chartFor')}
            value={compare}
            set={setCompare}
            options={d.kinds
              .filter((k) => named.includes(k.id))
              .map((k) => ({ value: k.id, label: say(k.name) }))}
          />
        </>
      )}
      {named.length > 0 && <Found notes={[...d.facts, d.crowd]} />}
    </>
  );
}
