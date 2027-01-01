import { useState } from 'react';
import { Facts, Icon, Printable, Say, Source, Toggle, type ActivityProps, type Note, type Text } from './kit';
import { words, type Ui } from './D-shared';

interface Data {
  ui: Ui;
  ideas: { id: string; text: Text; icon: string; help?: boolean; source: string }[];
  why: Note[];
}
export default function F95({ data, finish }: ActivityProps) {
  const d = data as Data;
  const w = words(d.ui);
  const [picked, setPicked] = useState<string[]>(['bag', 'tap']);
  const [own, setOwn] = useState(false);
  const cards = d.ideas.filter((i) => picked.includes(i.id));
  const n = cards.length + (own ? 1 : 0);
  return (
    <div>
      <p className="note">{w('never')}</p>
      <fieldset className="choice">
        <legend>
          {w('choose')} ({w('chosen', { n })})
        </legend>
        <ul
          className="options"
          style={{ gridTemplateColumns: 'repeat(auto-fill,minmax(min(100%,17rem),1fr))' }}
        >
          {d.ideas.map((i) => {
            const on = picked.includes(i.id);
            return (
              <li key={i.id}>
                <button
                  type="button"
                  aria-pressed={on}
                  disabled={!on && n >= 8}
                  className={on ? 'right' : ''}
                  style={{ display: 'flex', gap: 12, alignItems: 'center', height: '100%' }}
                  onClick={() => setPicked(on ? picked.filter((x) => x !== i.id) : [...picked, i.id])}
                >
                  <Art kind={i.icon} size={54} />
                  <span>
                    <Say text={i.text} /> {on && <Icon name="tick" size={18} />}
                  </span>
                </button>
              </li>
            );
          })}
        </ul>
      </fieldset>
      {n >= 8 && <p>{w('full')}</p>}
      <Toggle label={w('own')} on={own} set={(v) => (n < 8 || !v) && setOwn(v)} />
      {n === 0 ? (
        <p>{w('none')}</p>
      ) : (
        <Printable name={w('sheet')} onPrint={finish}>
          <p style={{ marginTop: 0 }}>{w('cut')}</p>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr' }}>
            {cards.map((i, k) => (
              <Card key={i.id} label={w('card')} art={i.icon} page={k === 4}>
                <Say text={i.text} />
                {i.help && (
                  <span style={{ display: 'block', fontSize: '0.875rem', fontWeight: 400, marginTop: 6 }}>
                    <Icon name="hand" size={16} /> {w('help')}
                  </span>
                )}
              </Card>
            ))}
            {own && (
              <Card label={w('card')} art="tell" page={cards.length === 4}>
                {w('ownText')}
                <span style={{ display: 'block', borderBottom: '2px solid #000', height: '2.2rem' }} />
                <span style={{ display: 'block', borderBottom: '2px solid #000', height: '2.2rem' }} />
              </Card>
            )}
          </div>
        </Printable>
      )}
      <Facts notes={d.why} />
      <p>
        {[...new Set(d.ideas.map((i) => i.source))].map((s) => (
          <span key={s}>
            <Source id={s} />{' '}
          </span>
        ))}
      </p>
    </div>
  );
}
function Card({
  label,
  art,
  page,
  children,
}: {
  label: string;
  art: string;
  page: boolean;
  children: React.ReactNode;
}) {
  return (
    <section
      className={page ? 'break' : ''}
      style={{
        border: '2px dashed #66757c',
        padding: '5mm',
        minHeight: '88mm',
        display: 'flex',
        flexDirection: 'column',
        breakInside: 'avoid',
      }}
    >
      <b style={{ font: '800 1.35rem var(--head)', color: '#0a4d61' }}>{label}</b>
      <div style={{ textAlign: 'center', margin: '0.6rem 0' }}>
        <Art kind={art} size={118} />
      </div>
      <div style={{ fontSize: '1.15rem', fontWeight: 700 }}>{children}</div>
    </section>
  );
}
/** Small drawings with an outline, so that they also print well in black and white. */
function Art({ kind, size }: { kind: string; size: number }) {
  const p: Record<string, React.ReactNode> = {
    bag: (
      <>
        <path d="M22 38h56l6 52H16z" fill="#f2b632" />
        <path d="M34 48V30q0-16 16-16t16 16v18" fill="none" />
        <path d="M36 70q14-16 28 0q-14 14-28 0zm28 0l10-7v14z" fill="#2f93b4" />
      </>
    ),
    tap: (
      <>
        <path d="M14 34h44q18 0 18 20v8H60v-6q0-6-6-6H14z" fill="#a9bfc7" />
        <path d="M34 34V20M22 18h24" fill="none" />
        <path d="M30 74l44-44" stroke="#b63d20" strokeWidth="7" fill="none" />
        <path d="M68 72q-9 12 0 16q9-4 0-16z" fill="#6cc3d8" />
      </>
    ),
    light: (
      <>
        <path d="M50 14a26 26 0 0116 46q-5 5-5 12H39q0-7-5-12a26 26 0 0116-46z" fill="#ffe9a8" />
        <path d="M40 80h20M43 88h14" fill="none" />
      </>
    ),
    bottle: (
      <>
        <path d="M38 12h24v12q10 6 10 18v40q0 8-8 8H36q-8 0-8-8V42q0-12 10-18z" fill="#6cc3d8" />
        <path d="M28 54q11-8 22 0t22 0v20H28z" fill="#0b6078" stroke="none" />
      </>
    ),
    reuse: (
      <>
        <path d="M26 40h48v44q0 6-6 6H32q-6 0-6-6z" fill="#c98d63" />
        <path d="M50 40V22m0 8q-14 0-16-14q15 0 16 14zm0-2q12 0 16-14q-15 0-16 14z" fill="#3f8f55" />
      </>
    ),
    walk: (
      <>
        <circle cx="52" cy="18" r="9" fill="#c98d63" />
        <path d="M50 30l-4 26 16 14 4 20M46 56L34 88M48 34l-16 14M52 36l16 12" fill="none" strokeWidth="7" />
      </>
    ),
    bin: (
      <>
        <path d="M26 34h48l-5 54H31z" fill="#3f8f55" />
        <path d="M20 34h60M40 34V24h20v10M42 46l2 32M58 46l-2 32" fill="none" />
      </>
    ),
    tell: (
      <>
        <path d="M14 20h72v44H48L30 82V64H14z" fill="#fff" />
        <path d="M30 42q16-18 32 0q-16 16-32 0zm32 0l10-8v16z" fill="#ef7d3c" />
      </>
    ),
    plant: (
      <>
        <path d="M12 74h76v14H12z" fill="#8a5d31" />
        <path d="M50 74V34" fill="none" />
        <path d="M50 50q-24 0-26-24q24 0 26 24zm0-10q20 0 24-22q-22 0-24 22z" fill="#5fae6c" />
      </>
    ),
    sort: (
      <>
        <path d="M10 40h36l-4 48H14z" fill="#2f93b4" />
        <path d="M54 40h36l-4 48H58z" fill="#f2b632" />
        <path d="M20 22h16v12H20zM66 16h12v18H66z" fill="#fff" />
      </>
    ),
    shore: (
      <>
        <path d="M10 76q0-34 36-34t38 34z" fill="#97a3a8" />
        <path d="M6 82q11-8 22 0t22 0 22 0 22 0" fill="none" stroke="#2f93b4" strokeWidth="6" />
        <path d="M50 14v18m-8-7l8 9 8-9" fill="none" />
      </>
    ),
    lunch: (
      <>
        <rect x="12" y="38" width="76" height="46" rx="8" fill="#6cc3d8" />
        <path d="M12 56h76M36 38v-8q0-8 14-8t14 8v8" fill="none" />
        <rect x="42" y="50" width="16" height="12" rx="3" fill="#f2b632" />
      </>
    ),
  };
  return (
    <svg
      viewBox="0 0 100 100"
      width={size}
      height={size}
      aria-hidden="true"
      stroke="#0c2b38"
      strokeWidth="4"
      strokeLinejoin="round"
      strokeLinecap="round"
      style={{ flex: '0 0 auto' }}
    >
      {p[kind]}
    </svg>
  );
}
