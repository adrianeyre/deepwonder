import { useEffect, useState } from 'react';
import { CREATURES, creature } from '../content';
import { litterTotal } from '../game/progress';
import type { Profile } from '../game/save';
import { useGame, useProfile } from '../game/store';
import { Choice, Dropdown, Icon, Printable, Say, Toggle, thumb, type ActivityProps, type Text } from './kit';
import { fill, words, type Ui } from './D-shared';
import { lineArt } from './D-lineart';

interface Data {
  ui: Ui;
  awards: { id: string; title: Text; text: Text; needs: string; how: Text }[];
}
const EARNED: Record<string, (p: Profile) => boolean> = {
  none: () => true,
  dive: (p) => p.dives > 0 || p.visited.length > 0,
  scan10: (p) => p.scanned.length >= 10,
  seen3: (p) => p.seen.length >= 3,
  mission: (p) => p.missionsDone.length > 0,
  litter: (p) => litterTotal(p) > 0,
};
export default function F46({ data, arg, finish }: ActivityProps) {
  const d = data as Data;
  const w = words(d.ui);
  const start = arg && creature(arg) ? arg : null;
  const [what, setWhat] = useState<'cert' | 'colour'>(start ? 'colour' : 'cert');
  return (
    <div>
      <Choice
        label={w('what')}
        value={what}
        set={setWhat}
        options={[
          { value: 'cert', label: w('cert') },
          { value: 'colour', label: w('colour') },
        ]}
      />
      {what === 'cert' ? (
        <Certificate d={d} finish={finish} />
      ) : (
        <Colouring d={d} start={start ?? 'clownfish'} finish={finish} />
      )}
    </div>
  );
}
function Certificate({ d, finish }: { d: Data; finish: () => void }) {
  const w = words(d.ui);
  const p = useProfile();
  const all = useGame((s) => s.unlocked);
  const open = d.awards.filter((a) => p && (all || EARNED[a.needs](p)));
  const [id, setId] = useState(open[0]?.id ?? 'curious');
  const [named, setNamed] = useState(false);
  const a = open.find((x) => x.id === id) ?? d.awards[d.awards.length - 1];
  const locked = d.awards.filter((x) => !open.includes(x));
  return (
    <>
      <Choice
        label={w('why')}
        value={a.id}
        set={setId}
        options={open.map((x) => ({ value: x.id, label: fill(x.title) }))}
      />
      {locked.length > 0 && (
        <p>
          <Icon name="lock" size={18} /> {w('locked', { what: locked.map((x) => fill(x.how)).join(' ') })}
        </p>
      )}
      <Toggle label={w('name')} note={w('nameNote')} on={named} set={setNamed} />
      <Printable name={w('cert')} onPrint={finish}>
        <div
          style={{
            border: '6px double #0b6078',
            borderRadius: 18,
            padding: '7mm 9mm',
            textAlign: 'center',
            position: 'relative',
            printColorAdjust: 'exact',
            WebkitPrintColorAdjust: 'exact',
          }}
        >
          <Waves />
          <p style={{ margin: '0 auto', letterSpacing: '0.08em', fontWeight: 700 }}>{'deepwonder'}</p>
          <h3 style={{ fontSize: '2.2rem', margin: '0.2em 0' }}>
            <Say text={a.title} />
          </h3>
          <p style={{ margin: '0 auto' }}>{w('to')}</p>
          {named && p ? (
            <p style={{ font: '700 2rem var(--head)', margin: '0.35em auto', overflowWrap: 'anywhere' }}>
              {p.name}
            </p>
          ) : (
            <p
              style={{
                borderBottom: '2px solid #000',
                width: '70%',
                height: '2.6rem',
                margin: '0.35em auto',
              }}
            />
          )}
          <p style={{ fontSize: '1.2rem', margin: '0 auto 1em' }}>
            <Say text={a.text} />
          </p>
          <div style={{ display: 'flex', justifyContent: 'center', gap: '4%' }}>
            {['clownfish', 'green-turtle', 'octopus'].map((c) => (
              <img key={c} src={thumb(c)} alt="" style={{ width: '28%' }} />
            ))}
          </div>
          <div style={{ display: 'flex', justifyContent: 'space-between', gap: 24, marginTop: '1.6em' }}>
            {['date', 'signed'].map((k) => (
              <span key={k} style={{ flex: 1, borderTop: '2px solid #000', paddingTop: 4 }}>
                {w(k)}
              </span>
            ))}
          </div>
          <Waves />
        </div>
      </Printable>
    </>
  );
}
const Waves = () => (
  <svg viewBox="0 0 600 26" width="100%" aria-hidden="true">
    {[0, 1].map((r) => (
      <path
        key={r}
        d={`M0 ${9 + r * 9}${Array.from({ length: 15 }, (_, i) => `q10 -9 20 0t20 0`.replace('q', i ? 't0 0q' : 'q')).join('')}`}
        fill="none"
        stroke={r ? '#0b6078' : '#38a9c4'}
        strokeWidth="3"
      />
    ))}
  </svg>
);
function Colouring({ d, start, finish }: { d: Data; start: string; finish: () => void }) {
  const w = words(d.ui);
  const [id, setId] = useState(start);
  const [art, setArt] = useState<{ id: string; src: string } | null>(null);
  useEffect(() => {
    let live = true;
    lineArt(id)
      .then((src) => live && setArt({ id, src }))
      .catch(() => live && setArt({ id, src: thumb(id) }));
    return () => {
      live = false;
    };
  }, [id]);
  const c = creature(id);
  return (
    <>
      <Dropdown
        label={w('creature')}
        value={id}
        set={setId}
        options={[...CREATURES]
          .sort((a, b) => a.name.localeCompare(b.name))
          .map((x) => ({ value: x.id, label: x.name }))}
      />
      {art?.id !== id ? (
        <p aria-live="polite">{w('drawing')}</p>
      ) : (
        <Printable name={`${w('colour')}: ${c.name}`} onPrint={finish}>
          <h3 style={{ fontSize: '2rem', margin: 0 }}>{c.name}</h3>
          <img
            src={art.src}
            alt={w('alt', { name: c.name })}
            style={{ width: '100%', maxHeight: '165mm', objectFit: 'contain', display: 'block' }}
          />
          <div style={{ display: 'flex', gap: 16, alignItems: 'center' }}>
            <figure style={{ margin: 0, flex: '0 0 26%', textAlign: 'center' }}>
              <img src={thumb(id)} alt="" style={{ width: '100%' }} />
              <figcaption>
                <small>{w('look')}</small>
              </figcaption>
            </figure>
            <div>
              <p>
                <Say text={c.look} />
              </p>
              <p>
                <b>{w('facts')}</b> <Say text={c.facts[0].text} />
              </p>
              <p>{w('background')}</p>
            </div>
          </div>
        </Printable>
      )}
    </>
  );
}
