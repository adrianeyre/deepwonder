import { type ReactNode, useState } from 'react';
import { Icon, Printable, Say, type ActivityProps, type Text } from './kit';
import { words, type Ui } from './D-shared';

interface Data {
  ui: Ui;
  quiet: Text[];
  acts: Text[];
  hunt: Text[];
  ask: Text[];
}
const SHEETS = ['watch', 'hunt', 'shape', 'ask'] as const;
type Sheet = (typeof SHEETS)[number];
const LINE = { borderBottom: '1px solid #66757c', height: '8mm' };
const BOX = { border: '1.5px solid #66757c', borderRadius: 8, padding: '2mm' };

export default function F183({ data, finish }: ActivityProps) {
  const d = data as Data;
  const w = words(d.ui);
  const [on, setOn] = useState<Sheet[]>(['watch', 'hunt']);
  const body: Record<Sheet, () => ReactNode> = {
    watch: () => (
      <>
        <p>
          <b>{w('animal')}</b> ____________________________
        </p>
        <p style={{ textAlign: 'right', margin: '0 0 1mm' }}>
          <b>{w('count')}</b>
        </p>
        {d.acts.map((a, i) => (
          <div
            key={i}
            style={{
              display: 'grid',
              gridTemplateColumns: '45% 1fr',
              minHeight: '10mm',
              border: '1px solid #66757c',
              marginTop: -1,
            }}
          >
            <span style={{ padding: '1.5mm 2mm', borderRight: '1px solid #66757c' }}>
              <Say text={a} />
            </span>
          </div>
        ))}
        <div style={{ ...BOX, height: '62mm', marginTop: '4mm' }}>{w('draw')}</div>
      </>
    ),
    hunt: () => (
      <ul
        style={{
          listStyle: 'none',
          padding: 0,
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fill,minmax(min(100%,52mm),1fr))',
          gap: '3mm',
        }}
      >
        {d.hunt.map((h, i) => (
          <li key={i} style={{ ...BOX, minHeight: '38mm', breakInside: 'avoid' }}>
            <span style={{ display: 'flex', gap: '2mm' }}>
              <span
                aria-hidden="true"
                style={{
                  flex: 'none',
                  width: '6mm',
                  height: '6mm',
                  border: '2px solid #0c2b38',
                  borderRadius: 3,
                }}
              />
              <Say text={h} />
            </span>
          </li>
        ))}
      </ul>
    ),
    shape: () =>
      (['fast', 'hides', 'bottom'] as const).map((k) => (
        <div
          key={k}
          style={{
            ...BOX,
            height: '56mm',
            marginBottom: '3mm',
            display: 'flex',
            flexDirection: 'column',
            justifyContent: 'space-between',
            breakInside: 'avoid',
          }}
        >
          <b>{w(k)}</b>
          <span style={LINE}>{w('why')}</span>
        </div>
      )),
    ask: () =>
      d.ask.map((q, i) => (
        <div key={i} style={{ marginBottom: '4mm', breakInside: 'avoid' }}>
          <b>
            <Say text={q} />
          </b>
          <div style={LINE} />
          <div style={LINE} />
          <div style={LINE} />
        </div>
      )),
  };
  const list = SHEETS.filter((s) => on.includes(s));
  return (
    <div>
      <p className="note">{w('any')}</p>
      <fieldset className="choice">
        <legend>{w('choose')}</legend>
        <div>
          {SHEETS.map((s) => (
            <button
              key={s}
              type="button"
              aria-pressed={on.includes(s)}
              onClick={() => setOn(on.includes(s) ? on.filter((x) => x !== s) : [...on, s])}
            >
              {on.includes(s) && <Icon name="tick" size={16} />} {w(s)}
            </button>
          ))}
        </div>
      </fieldset>
      {list.length === 0 ? (
        <p>{w('none')}</p>
      ) : (
        <Printable name={w('sheet')} onPrint={finish}>
          {list.map((s, i) => (
            <section key={s} className={i ? 'break' : ''} style={{ marginBottom: '8mm' }}>
              <h2 style={{ margin: 0 }}>{w(s)}</h2>
              <p>{w(`${s}N`)}</p>
              {body[s]()}
              <div
                style={{
                  background: '#e8f3f6',
                  borderRadius: 8,
                  padding: '2mm 4mm',
                  marginTop: '4mm',
                  breakInside: 'avoid',
                }}
              >
                <b>{w('quiet')}</b>
                <ul style={{ margin: 0, paddingLeft: '5mm' }}>
                  {d.quiet.slice(0, i ? 3 : 5).map((q, k) => (
                    <li key={k}>
                      <Say text={q} />
                    </li>
                  ))}
                </ul>
              </div>
            </section>
          ))}
        </Printable>
      )}
    </div>
  );
}
