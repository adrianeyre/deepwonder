import { useRef, useState } from 'react';
import { z } from 'zod';
import { Cards, Line, blob, fill, wave, type Note, type Text } from './c-shared';
import { Drawing, Good, Pic, ReadButton, Say, Toggle, useMade, useScanned, type ActivityProps } from './kit';
import { attack, bus, context } from '../audio/sound';
import { creature, say } from '../content';

type Cry = 'long' | 'soft' | 'mew';
interface Mood {
  id: string;
  groups: string[];
  call: Cry;
  text: Text;
}
const Shape = z.object({ sound: z.boolean(), move: z.boolean() });

/** A short, soft gull call made from a sliding tone. It goes through the effects volume, like every other sound. */
function cry(kind: Cry) {
  const c = context();
  if (!c || c.state !== 'running') return;
  for (let i = 0; i < (kind === 'long' ? 3 : 1); i++) {
    const t = c.currentTime + i * 0.34;
    const o = c.createOscillator();
    const f = c.createBiquadFilter();
    const g = c.createGain();
    const len = kind === 'soft' ? 0.14 : kind === 'mew' ? 0.5 : 0.26;
    o.type = 'sawtooth';
    o.frequency.setValueAtTime(kind === 'soft' ? 620 : 760, t);
    o.frequency.linearRampToValueAtTime(kind === 'mew' ? 940 : 1120, t + len * 0.35);
    o.frequency.linearRampToValueAtTime(kind === 'soft' ? 560 : 680, t + len);
    f.type = 'bandpass';
    f.frequency.value = 1700;
    f.Q.value = 1.4;
    g.gain.setValueAtTime(0, t);
    g.gain.linearRampToValueAtTime(0.09, t + attack(0.05));
    g.gain.exponentialRampToValueAtTime(0.0005, t + len + attack(0));
    o.connect(f).connect(g).connect(bus('effects'));
    o.start(t);
    o.stop(t + len + 0.05 + attack(0));
  }
}
function gull(
  g: CanvasRenderingContext2D,
  x: number,
  y: number,
  s: number,
  mood: string | null,
  since: number,
  move: boolean,
) {
  const t = move ? s : 0;
  const k = mood && move ? Math.max(0, 1 - since / 2.6) : mood ? 0.6 : 0;
  const up = mood === 'bird' ? 26 * k : mood === 'big' ? -26 * k : mood === 'food' ? -8 * k : 0;
  const tilt = mood === 'odd' ? 0.42 * k : mood === 'bird' ? -0.5 * k : mood === 'food' ? 0.35 * k : 0;
  const breathe = Math.sin(t * 1.6) * 1.5;
  g.save();
  g.translate(x, y);
  g.strokeStyle = '#e39aa6';
  g.lineWidth = 6;
  g.lineCap = 'round';
  for (const lx of [-10, 16]) {
    g.beginPath();
    g.moveTo(lx, 40);
    g.lineTo(lx, 86);
    g.moveTo(lx - 10, 88);
    g.lineTo(lx + 16, 88);
    g.stroke();
  }
  blob(g, 0, breathe, 84, 48, '#f8f8f4', 0.12);
  blob(g, 6, 14 + breathe, 60, 30, '#e3e6e6', 0.12);
  // The folded wing, with the black tip and white spots of a herring gull.
  g.fillStyle = '#a9b6be';
  g.beginPath();
  g.moveTo(36, -30 + breathe);
  g.quadraticCurveTo(-30, -56 + breathe, -84, 4 + breathe);
  g.quadraticCurveTo(-30, 30 + breathe, 34, 8 + breathe);
  g.fill();
  g.fillStyle = '#20262b';
  g.beginPath();
  g.moveTo(-60, -14 + breathe);
  g.lineTo(-132, 12 + breathe);
  g.lineTo(-66, 14 + breathe);
  g.fill();
  blob(g, -96, 6 + breathe, 5, 3, '#fff');
  blob(g, -80, 5 + breathe, 5, 3, '#fff');
  // A small bandage, because one wing did not mend.
  g.save();
  g.translate(-12, -14 + breathe);
  g.rotate(-0.3);
  g.fillStyle = '#f3ddc0';
  g.fillRect(-13, -9, 26, 18);
  g.strokeStyle = '#c9a77c';
  g.lineWidth = 2;
  g.strokeRect(-13, -9, 26, 18);
  g.restore();
  g.fillStyle = '#f8f8f4';
  g.beginPath();
  g.moveTo(30, -26 + breathe);
  g.quadraticCurveTo(50, -60 - up, 56, -92 - up);
  g.lineTo(98, -82 - up);
  g.quadraticCurveTo(96, -30, 74, 14 + breathe);
  g.fill();
  g.translate(76, -94 - up + breathe);
  g.rotate(tilt + Math.sin(t * 0.7) * 0.05);
  blob(g, 0, 0, 30, 26, '#fbfbf8');
  const beak = mood && move && since < 1 ? Math.abs(Math.sin(since * 9)) * 9 : 0;
  g.fillStyle = '#f0b429';
  g.beginPath();
  g.moveTo(24, -9);
  g.quadraticCurveTo(58, -8 - beak, 66, 7 - beak);
  g.lineTo(26, 5);
  g.fill();
  g.beginPath();
  g.moveTo(24, 5);
  g.lineTo(58, 8 + beak);
  g.lineTo(26, 13);
  g.fill();
  blob(g, 50, 8 + beak * 0.8, 4, 3, '#c9372c');
  const blink = move && t % 5 < 0.13;
  blob(g, 9, -5, 6.5, blink ? 1 : 6.5, '#f5d34a');
  if (!blink) blob(g, 10, -5, 3, 3, '#111');
  g.restore();
}

export default function F65({ data, finish }: ActivityProps) {
  const d = data as {
    moods: Mood[];
    calls: Record<Cry, Text>;
    notes: Note[];
    wildNotes: Note[];
  } & Record<
    | 'intro'
    | 'made'
    | 'tell'
    | 'none'
    | 'sound'
    | 'move'
    | 'moveNote'
    | 'soundNote'
    | 'scene'
    | 'sees'
    | 'facts'
    | 'wild',
    Text
  >;
  const [set, save] = useMade('F65', Shape, { sound: true, move: true });
  const scanned = useScanned().map(creature).filter(Boolean);
  const [told, setTold] = useState<{ id: string; mood: Mood } | null>(null);
  const start = useRef<number | null>(null);
  return (
    <>
      <Drawing
        height={330}
        label={say(d.scene)}
        draw={(g, s, w, h) => {
          fill(g, 0, 0, w, h * 0.6, '#9fd0e4', '#eef6f3');
          for (let i = 0; i < 4; i++)
            blob(g, 90 + i * 190, 50 + (i % 2) * 26, 70, 15, 'rgba(255,255,255,0.7)');
          wave(g, h * 0.56, w, h, 4, s * 0.4, '#4c9db5', 50);
          wave(g, h * 0.66, w, h, 5, s * 0.5 + 2, '#2d7f9a', 70);
          fill(g, 0, h * 0.9, w, h * 0.1, '#a86b38', '#7c4a22');
          g.fillStyle = '#c98a4c';
          g.beginPath();
          g.roundRect(-10, h * 0.79, w + 20, 18, 9);
          g.fill();
          g.fillStyle = '#8f5a2c';
          for (let i = 0; i < 6; i++) g.fillRect(40 + i * 128, h * 0.84, 14, h);
          start.current ??= s;
          gull(g, w * 0.46, h * 0.52, s, told?.mood.id ?? null, s - start.current, set.move);
          if (told) {
            const text = say(d.calls[told.mood.call]);
            g.font = '700 22px Atkinson, sans-serif';
            const tw = g.measureText(text).width + 30;
            g.fillStyle = '#fff';
            g.beginPath();
            g.roundRect(w * 0.68, 26, tw, 44, 14);
            g.fill();
            g.fillStyle = '#0c2b38';
            g.fillText(text, w * 0.68 + 15, 55);
          }
        }}
      />
      <div aria-live="polite">
        <p className="note">
          <Say text={told ? told.mood.text : d.sees} />{' '}
          <ReadButton small text={told ? told.mood.text : d.sees} />
        </p>
      </div>
      <p>
        <Say text={d.intro} /> <ReadButton small text={d.intro} />{' '}
        <small>
          <Say text={d.made} />
        </small>
      </p>
      <h3>
        <Say text={d.tell} />
      </h3>
      {scanned.length ? (
        <Cards
          items={scanned.map((c) => ({ id: c.id, name: { easy: c.name, full: c.name } }))}
          value={told?.id ?? null}
          label={d.tell}
          picture={(c) => <Pic id={c.id} size={96} alt="" />}
          set={(id) => {
            const mood = d.moods.find((m) => m.groups.includes(creature(id).group)) ?? d.moods[0];
            start.current = null;
            setTold({ id, mood });
            if (set.sound) cry(mood.call);
            finish();
          }}
        />
      ) : (
        <p className="note">
          <Say text={d.none} />
        </p>
      )}
      <Toggle
        label={say(d.sound)}
        note={say(d.soundNote)}
        on={set.sound}
        set={(sound) => save({ ...set, sound })}
      />
      <Toggle
        label={say(d.move)}
        note={say(d.moveNote)}
        on={set.move}
        set={(move) => save({ ...set, move })}
      />
      <Good>
        <h3>
          <Say text={d.wild} />
        </h3>
        {d.wildNotes.map((n, i) => (
          <Line key={i} note={n} />
        ))}
      </Good>
      <h3>
        <Say text={d.facts} />
      </h3>
      {d.notes.map((n, i) => (
        <Line key={i} note={n} />
      ))}
    </>
  );
}
