// A canvas has no other tag that a screen reader would call a picture.
/* oxlint-disable jsx-a11y/prefer-tag-over-role */
import { useEffect, useRef, useState, type ReactNode } from 'react';
import soundsJson from '../../content/sounds.json';
import { recording } from '../audio/sound';
import { creature, say, t, type Creature } from '../content';
import { Icon, Pic, spectrogram, type Text } from './kit';
import './b.css';

export interface Sound {
  file: string;
  creature: string | null;
  name: Text;
  what: Text;
  source: string;
}
export const SOUNDS = soundsJson as Sound[];
export const soundOf = (file: string) => SOUNDS.find((s) => s.file === file)!;

/** A number that differs each time an activity is opened, for dealing things out in a new order. */
export const useSeed = () => {
  const [seed, set] = useState(() => (Date.now() % 100000) + 1);
  return [seed, () => set((s) => (s * 31 + 7) % 100003)] as const;
};
export const fill = (x: Text, vars: Record<string, string | number>) =>
  Object.entries(vars).reduce((s, [k, v]) => s.replaceAll(`{${k}}`, String(v)), say(x));

/** The sound pattern of a recording, drawn straight away and without playing it. */
export function Pattern({
  file,
  label,
  width = 360,
  height = 110,
}: {
  file: string;
  label: string;
  width?: number;
  height?: number;
}) {
  const ref = useRef<HTMLCanvasElement>(null);
  const [bad, setBad] = useState(false);
  useEffect(() => {
    let live = true;
    void recording(file).then((b) => {
      const g = ref.current?.getContext('2d');
      if (!live) return;
      if (b && g) spectrogram(b, g, width, height);
      setBad(!b);
    });
    return () => {
      live = false;
    };
  }, [file, width, height]);
  return (
    <>
      <canvas
        ref={ref}
        className="b-pattern"
        width={width}
        height={height}
        role="img"
        aria-label={t('patternOf', { name: label })}
      />
      {bad && <small>{t('soundMissing')}</small>}
    </>
  );
}

export interface Card {
  id: string;
  name: string;
  pic?: string;
  art?: ReactNode;
}
/** Picture buttons for choosing one answer. */
export function Cards({
  list,
  tried = [],
  right,
  picked,
  onPick,
}: {
  list: Card[];
  tried?: string[];
  right?: string | null;
  picked?: string | null;
  onPick: (id: string) => void;
}) {
  return (
    <ul className="b-cards">
      {list.map((c) => (
        <li key={c.id}>
          <button
            type="button"
            className={right === c.id ? 'right' : ''}
            aria-pressed={picked === undefined ? undefined : picked === c.id}
            disabled={tried.includes(c.id) || (!!right && right !== c.id)}
            onClick={() => !right && onPick(c.id)}
          >
            {c.pic && <Pic id={c.pic} size={130} alt="" />}
            {c.art}
            <span>
              {c.name} {right === c.id && <Icon name="tick" />}
            </span>
          </button>
        </li>
      ))}
    </ul>
  );
}
export const card = (id: string): Card => ({ id, name: creature(id).name, pic: id });

/** Yes or no questions that the content data can answer exactly, for the guessing games. */
const at =
  (...sites: string[]) =>
  (c: Creature) =>
    sites.includes(c.site);
const of =
  (...groups: Creature['group'][]) =>
  (c: Creature) =>
    groups.includes(c.group);
export const FEATURES: Record<string, (c: Creature) => boolean> = {
  backbone: of('mammal', 'bird', 'reptile', 'bony fish', 'shark or ray', 'amphibian', 'jawless fish'),
  lungs: of('mammal', 'bird', 'reptile'),
  mammal: of('mammal'),
  bird: of('bird'),
  reptile: of('reptile'),
  fish: of('bony fish', 'shark or ray', 'jawless fish'),
  shark: of('shark or ray'),
  crustacean: of('crustacean'),
  mollusc: of('mollusc'),
  sting: of('cnidarian'),
  big: (c) => c.size.metres > 1.8,
  small: (c) => c.size.metres < 0.18,
  icy: at('arctic', 'antarctic', 'baikal'),
  fresh: at('amazon', 'baikal'),
  deep: at('deep', 'vents', 'mariana'),
  extinct: (c) => c.status.code === 'EX',
};
