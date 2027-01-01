import { useMemo, useState } from 'react';
import { creature } from '../content';
import { Button, Icon, Pic, Printable, Say, Slider, type ActivityProps, type Text } from './kit';
import { KeyArea, Tiles, words, type Ui } from './D-shared';
import { PAPERS, layout, pieces } from './D-paper';
import { FoldView, NetSheet } from './D-sheet';

interface Data {
  ui: Ui;
  needs: Text[];
  steps: Text[];
  extra: Record<string, Text>;
}
/** The space that both A4 and US Letter paper leave inside the margins, in millimetres. */
const [WIDE, HIGH] = [182, 214];
const CASE: Record<string, string> = {
  clownfish: 'mid',
  orca: 'easy',
  'emperor-penguin': 'easy',
  'green-turtle': 'mid',
};

export default function F176({ data, finish }: ActivityProps) {
  const d = data as Data;
  const w = words(d.ui);
  const [id, setId] = useState('orca');
  const [t, setT] = useState(0);
  const [turn, setTurn] = useState(-0.55);
  const paper = PAPERS.find((p) => p.id === id) ?? PAPERS[0];
  const list = useMemo(() => pieces(paper), [paper]);
  const pages = useMemo(() => layout(list, WIDE, HIGH), [list]);
  const name = creature(paper.id).name;
  const long = (p: (typeof PAPERS)[number]) => {
    const x = p.bodies.flatMap((b) => b.secs.map((s) => s[0]));
    return Math.round((Math.max(...x) - Math.min(...x)) / 10);
  };
  const label = w('sheet', { name });
  return (
    <div>
      <Tiles
        label={w('which')}
        value={id}
        set={(v) => {
          setId(v);
          setT(0);
        }}
        options={PAPERS.map((p) => ({
          value: p.id,
          label: creature(p.id).name,
          art: <Pic id={p.id} size={116} alt="" />,
          note: `${w(CASE[p.id] ?? 'hard')}, ${w('level', { n: pieces(p).length })}`,
        }))}
      />
      <h3>{w('see')}</h3>
      <KeyArea
        label={w('canvas', { name, n: Math.round(t * 100) })}
        move={(dx, dy) => {
          setTurn(turn + dx * 0.25);
          setT(Math.max(0, Math.min(1, t - dy * 0.1)));
        }}
      >
        <FoldView
          paper={paper}
          amount={t}
          turn={turn}
          label={w('canvas', { name, n: Math.round(t * 100) })}
        />
      </KeyArea>
      <Slider
        label={w('fold')}
        min={0}
        max={1}
        step={0.05}
        value={t}
        set={setT}
        show={w('pct', { n: Math.round(t * 100) })}
      />
      <div className="row wrap">
        <Button kind="main" icon={t < 0.5 ? 'play' : 'again'} onClick={() => setT(t < 0.5 ? 1 : 0)}>
          {w(t < 0.5 ? 'play' : 'flat')}
        </Button>
        <Button icon="auto" onClick={() => setTurn(turn + 0.6)}>
          {w('turn')}
        </Button>
      </div>
      <Printable name={label} onPrint={finish}>
        <h3 style={{ marginTop: 0 }}>{label}</h3>
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit,minmax(min(100%,15rem),1fr))',
            gap: '0 1.5rem',
          }}
        >
          <div>
            <h4>{w('need')}</h4>
            <ul>
              {d.needs.map((n, i) => (
                <li key={i}>
                  <Say text={n} />
                </li>
              ))}
            </ul>
            <p>
              <Icon name="hand" size={18} /> {w('help')}
            </p>
            <p>{w('paper')}</p>
            <p>{w('size', { n: long(paper) })}</p>
          </div>
          <div>
            <h4>{w('key')}</h4>
            <Key kind="cut" text={w('cut')} />
            <Key kind="fold" text={w('foldL')} />
            <Key kind="glue" text={w('glue')} />
          </div>
        </div>
        <h4>{w('steps')}</h4>
        <ol>
          {[...d.steps, d.extra[paper.id]].filter(Boolean).map((s, i) => (
            <li key={i}>
              <Say text={s} />
            </li>
          ))}
        </ol>
        {pages.map((items, i) => (
          <div key={i} className="break">
            <p style={{ margin: '0 0 1mm', fontWeight: 700 }}>
              {label}. {w('page', { n: i + 1, all: pages.length })}
            </p>
            <NetSheet
              items={items}
              width={WIDE}
              label={`${label}. ${w('page', { n: i + 1, all: pages.length })}`}
              name={({ piece, n }) => {
                const body = ['sideA', 'sideB', 'top', 'bottom'].includes(piece.name);
                return w('piece', { n, name: body ? `${w(piece.of)}, ${w(piece.name)}` : w(piece.name) });
              }}
            />
          </div>
        ))}
      </Printable>
    </div>
  );
}
const Key = ({ kind, text }: { kind: 'cut' | 'fold' | 'glue'; text: string }) => (
  <p style={{ display: 'flex', gap: 10, alignItems: 'center', margin: '0.4rem 0' }}>
    <svg width="56" height="16" aria-hidden="true" style={{ flex: 'none' }}>
      {kind === 'glue' && <rect width="56" height="16" rx="4" fill="#8d938d" />}
      {kind === 'glue' && <path d="M4 8H52" stroke="#fff" strokeWidth="5" />}
      <path
        d="M4 8H52"
        stroke="#000"
        strokeWidth="2.4"
        strokeDasharray={kind === 'cut' ? undefined : '8 5'}
      />
    </svg>
    <span>{text}</span>
  </p>
);
