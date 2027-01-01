import { type ReactNode, useState } from 'react';
import { z } from 'zod';
import { Fact, Facts, Good, Slider, useMade, type ActivityProps, type Note } from './kit';
import { Meter, TextBox, words, type Ui } from './D-shared';

interface Data {
  ui: Ui;
  facts: Note[];
  real: { name: string; art: string; note: Note }[];
}
const PARTS = ['porch', 'bunk', 'galley', 'lab', 'air', 'scrub', 'batt', 'cable'] as const;
type Part = (typeof PARTS)[number];
const Shape = z.object({
  name: z.string().max(24),
  crew: z.number().int().min(1).max(9),
  days: z.number().int().min(1).max(60),
  slots: z.array(z.enum(PARTS).nullable()).length(12),
});
const EMPTY: z.infer<typeof Shape> = {
  name: '',
  crew: 4,
  days: 10,
  slots: [null, null, null, null, null, 'bunk', null, null, null, 'porch', null, null],
};
const USES: Record<Part, number> = {
  porch: 1,
  bunk: 1,
  galley: 3,
  lab: 3,
  air: 0,
  scrub: 1,
  batt: 0,
  cable: 0,
};
/** Kilograms of oxygen that one person uses in a day. */
const OXYGEN = 0.84;

export default function F178({ data, finish }: ActivityProps) {
  const d = data as Data;
  const w = words(d.ui);
  const [q, save] = useMade('F178', Shape, EMPTY);
  const [part, setPart] = useState<Part | 'clear'>('bunk');
  const count = (p: Part) => q.slots.filter((s) => s === p).length;
  const beds = count('bunk') * 3;
  const oxygen = count('air') * 60;
  const need = Math.ceil(q.crew * q.days * OXYGEN);
  const clean = count('scrub') * 4;
  const made = count('cable') * 12 + count('batt') * 4;
  const used = q.slots.reduce((n, s) => n + (s ? USES[s] : 0), 0);
  const problems = [
    !count('porch') && 'fPorch',
    beds < q.crew && 'fBeds',
    oxygen < need && 'fAir',
    clean < q.crew && 'fScrub',
    made < used && 'fPower',
    !count('galley') && 'fGalley',
    !count('lab') && 'fLab',
  ].filter((x) => typeof x === 'string');
  const update = (x: Partial<typeof q>) => save({ ...q, ...x });
  const status = (ok: boolean) => w(ok ? 'ok' : 'short');
  const what = q.slots
    .map((s) => (s ? w(s) : ''))
    .filter(Boolean)
    .join(', ');
  return (
    <div>
      <div className="grid">
        <div>
          <TextBox label={w('name')} value={q.name} max={24} set={(name) => update({ name })} />
          <Slider
            label={w('crew')}
            min={1}
            max={9}
            step={1}
            value={q.crew}
            set={(crew) => update({ crew })}
            show={w('crewN', { n: q.crew })}
          />
          <Slider
            label={w('days')}
            min={1}
            max={60}
            step={1}
            value={q.days}
            set={(days) => update({ days })}
            show={w('daysN', { n: q.days })}
          />
        </div>
        <div>
          <Meter
            name={w('beds')}
            have={beds}
            need={q.crew}
            ok={beds >= q.crew}
            show={w('bedsS', { a: beds, b: q.crew })}
            status={status(beds >= q.crew)}
          />
          <Meter
            name={w('oxygen')}
            have={oxygen}
            need={need}
            ok={oxygen >= need}
            show={w('oxygenS', { a: oxygen, b: need })}
            status={status(oxygen >= need)}
          />
          <Meter
            name={w('clean')}
            have={clean}
            need={q.crew}
            ok={clean >= q.crew}
            show={w('cleanS', { a: clean, b: q.crew })}
            status={status(clean >= q.crew)}
          />
          <Meter
            name={w('power')}
            have={made}
            need={used}
            ok={made >= used}
            show={w('powerS', { a: made, b: used })}
            status={status(made >= used)}
          />
        </div>
      </div>
      <fieldset className="choice">
        <legend>{w('parts')}</legend>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill,minmax(8.6rem,1fr))' }}>
          {PARTS.map((p) => (
            <button
              key={p}
              type="button"
              aria-pressed={part === p}
              onClick={() => setPart(p)}
              style={{ display: 'grid', justifyItems: 'center', alignContent: 'start', padding: 8 }}
            >
              <Module kind={p} size={74} />
              <span>{w(p)}</span>
              <span style={{ fontWeight: 400, fontSize: '0.875rem' }}>{w(`${p}N`)}</span>
            </button>
          ))}
          <button type="button" aria-pressed={part === 'clear'} onClick={() => setPart('clear')}>
            {w('clear')}
          </button>
        </div>
      </fieldset>
      <section
        aria-label={w('canvas', { what })}
        style={{
          background:
            'radial-gradient(ellipse 60% 70% at 50% 0,#bfeef8aa,transparent),linear-gradient(#4db1cc,#0d5474 74%,#c5a66d 74.5%,#8f7443)',
          borderRadius: 16,
          padding: '3.4rem 0.6rem 2.6rem',
          position: 'relative',
        }}
      >
        <b
          style={{
            position: 'absolute',
            top: 12,
            left: 14,
            right: 14,
            color: '#062a38',
            overflowWrap: 'anywhere',
            fontSize: '1.15rem',
          }}
        >
          {q.name}
        </b>
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(4,minmax(0,1fr))',
            maxWidth: 660,
            margin: '0 auto',
          }}
        >
          {q.slots.map((s, i) => (
            <button
              key={i}
              type="button"
              aria-label={w('place', { n: i + 1, what: w(s ?? 'empty') })}
              onClick={() => {
                const slots = [...q.slots];
                slots[i] = part === 'clear' || s === part ? null : part;
                update({ slots });
                const now = slots.filter(Boolean).length;
                if (now > 6) finish();
              }}
              style={{
                padding: 0,
                background: s ? 'none' : '#ffffff22',
                border: s ? 0 : '2px dashed #ffffffb0',
                margin: s ? 0 : 5,
                borderRadius: 12,
                cursor: 'pointer',
                aspectRatio: '1.25',
                overflow: 'hidden',
                display: 'grid',
                placeItems: 'center',
              }}
            >
              {s ? <Module kind={s} /> : <span style={{ color: '#fff', fontWeight: 700 }}>{i + 1}</span>}
            </button>
          ))}
        </div>
      </section>
      <div aria-live="polite">
        {problems.length === 0 ? (
          <Good>{w('good')}</Good>
        ) : (
          <>
            <h3>{w('problems')}</h3>
            {problems.map((p) => (
              <p key={p} className="note">
                {w(p)}
              </p>
            ))}
          </>
        )}
      </div>
      <Facts notes={d.facts} />
      <h3>{w('real')}</h3>
      <div className="grid">
        {d.real.map((r) => (
          <section key={r.name}>
            <Real kind={r.art} />
            <h4>{r.name}</h4>
            <Fact note={r.note} />
          </section>
        ))}
      </div>
      <p>{w('simple')}</p>
      <p>
        <small>{w('saved')}</small>
      </p>
    </div>
  );
}
const INK = '#062a38';
/** One room of the station, cut away so that the inside can be seen. */
function Module({ kind, size }: { kind: Part; size?: number }) {
  const inside: Record<Part, ReactNode> = {
    bunk: (
      <>
        {[26, 46, 66].map((y) => (
          <g key={y}>
            <rect x="24" y={y} width="62" height="9" fill="#fff" />
            <rect x="24" y={y - 4} width="15" height="7" rx="3" fill="#cfe6ee" />
            <rect x="41" y={y - 2} width="45" height="9" fill="#c23b22" />
          </g>
        ))}
        <path d="M94 18V78M106 18V78M94 32H106M94 46H106M94 60H106" fill="none" />
      </>
    ),
    galley: (
      <>
        <rect x="20" y="54" width="54" height="24" fill="#b9834a" />
        <rect x="26" y="42" width="18" height="12" fill="#8fa3ab" />
        <path d="M30 38q3 -5 0 -9M38 38q3 -5 0 -9" fill="none" stroke="#fff" />
        <circle cx="96" cy="56" r="15" fill="#fff" />
        <path d="M96 71V80" />
        <path d="M89 57q7 -9 14 0q-7 8 -14 0z" fill="#f28a3a" />
      </>
    ),
    lab: (
      <>
        <rect x="18" y="56" width="88" height="6" fill="#fff" />
        <path d="M24 62V79M100 62V79" />
        <path d="M34 32h12M37 32v9l-9 15h24l-9 -15v-9" fill="#9fe0c0" />
        <path d="M74 56l7 -24l9 3l-6 16M70 56h22" fill="none" strokeWidth="5" />
      </>
    ),
    air: (
      <>
        {[22, 50, 78].map((x) => (
          <g key={x}>
            <rect x={x} y="28" width="22" height="50" rx="10" fill="#fff" />
            <rect x={x} y="46" width="22" height="13" fill="#2f93b4" />
            <path d={`M${x + 11} 28v-7`} strokeWidth="5" />
          </g>
        ))}
      </>
    ),
    scrub: (
      <>
        <rect x="24" y="24" width="72" height="52" rx="6" fill="#dfe9ec" />
        <circle cx="60" cy="50" r="20" fill="#fff" />
        {[0, 90, 180, 270].map((a) => (
          <path
            key={a}
            d="M60 50q12 -16 2 -19q-12 4 -2 19z"
            fill="#3e9a63"
            transform={`rotate(${a} 60 50)`}
          />
        ))}
      </>
    ),
    batt: (
      <>
        {[20, 53, 86].map((x) => (
          <g key={x}>
            <rect x={x} y="34" width="24" height="42" fill="#3e9a63" />
            <rect x={x + 7} y="28" width="10" height="7" fill={INK} />
            <path d={`M${x + 14} 42l-7 13h9l-6 13`} fill="none" stroke="#ffe08a" strokeWidth="4" />
          </g>
        ))}
      </>
    ),
    cable: (
      <>
        <path d="M60 0V34" strokeWidth="9" stroke="#f2b632" />
        <rect x="34" y="34" width="52" height="38" rx="6" fill="#4b5f69" />
        <path d="M64 38l-13 17h12l-6 14l17 -20h-12z" fill="#ffe08a" strokeWidth="2" />
      </>
    ),
    porch: (
      <>
        <path d="M24 72V54H96V72" fill="#8fa3ab" />
        <rect x="38" y="54" width="44" height="34" fill="#4db1cc" />
        <path d="M38 58q7 -5 14 0t14 0t16 0" fill="none" stroke="#fff" />
        <circle cx="60" cy="38" r="9" fill="#e2b48c" />
        <path d="M52 38h16v6h-16zM48 54q12 -12 24 0" fill={INK} />
      </>
    ),
  };
  return (
    <svg
      viewBox="0 0 120 96"
      width={size ?? '100%'}
      aria-hidden="true"
      style={{ display: 'block' }}
      stroke={INK}
      strokeWidth="3"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <rect x="0" y="40" width="120" height="18" fill="#8fa3ab" />
      <rect x="6" y="8" width="108" height="76" rx="20" fill="#f2b632" />
      <rect
        x="13"
        y="15"
        width="94"
        height="65"
        rx="14"
        fill={['bunk', 'galley', 'lab', 'porch'].includes(kind) ? '#fdf0cf' : '#bcd8e0'}
      />
      {inside[kind]}
      <path d="M22 84v10M98 84v10" strokeWidth="6" />
    </svg>
  );
}
function Real({ kind }: { kind: string }) {
  return (
    <svg
      viewBox="0 0 260 150"
      aria-hidden="true"
      style={{ width: '100%', borderRadius: 12, display: 'block' }}
      stroke={INK}
      strokeWidth="3"
      strokeLinejoin="round"
    >
      <rect width="260" height="150" fill="#2f8fae" stroke="none" />
      <path d="M0 128Q70 116 130 126T260 122V150H0Z" fill="#c5a66d" stroke="none" />
      {kind === 'aquarius' && (
        <>
          <path d="M66 98V128M194 98V128M50 128H84M178 128H212M66 98L194 98" strokeWidth="6" fill="none" />
          <rect x="52" y="56" width="140" height="42" rx="20" fill="#f2c23a" />
          <rect x="190" y="62" width="34" height="46" fill="#e2a92a" />
          <circle cx="84" cy="77" r="11" fill="#cdf1f8" />
          <circle cx="122" cy="77" r="11" fill="#cdf1f8" />
          <path d="M150 56V24" strokeWidth="5" />
        </>
      )}
      {kind === 'tektite' && (
        <>
          <rect x="44" y="118" width="172" height="12" fill="#8fa3ab" />
          <path d="M58 118V46q30 -16 60 0V118ZM142 118V46q30 -16 60 0V118Z" fill="#f4f6f5" />
          <rect x="118" y="82" width="24" height="16" fill="#d5dde0" />
          {[88, 172].map((x) => (
            <g key={x}>
              <circle cx={x} cy="64" r="10" fill="#9fdceb" />
              <circle cx={x} cy="96" r="7" fill="#9fdceb" />
            </g>
          ))}
        </>
      )}
      {kind === 'conshelf' && (
        <>
          {[0, 72, 144, 216, 288].map((a) => (
            <rect
              key={a}
              x="116"
              y="80"
              width="28"
              height="60"
              rx="14"
              fill="#f2c23a"
              transform={`translate(0 -8) scale(1 .62) rotate(${a} 130 132)`}
            />
          ))}
          <ellipse cx="130" cy="74" rx="30" ry="22" fill="#ffd65c" />
          <circle cx="130" cy="72" r="9" fill="#cdf1f8" />
          <path d="M130 52V6" strokeWidth="4" strokeDasharray="8 5" />
          <path d="M92 104V128M168 104V128M130 120V132" strokeWidth="5" />
        </>
      )}
    </svg>
  );
}
