import { useState } from 'react';
import { Fact, Icon, Printable, Say, type ActivityProps, type Note, type Text } from './kit';
import { Tiles, fill, words, type Ui } from './D-shared';
import { LabArt, Sources } from './D-art';

interface Lab {
  id: string;
  name: Text;
  time: Text;
  help: Text | null;
  needs: Text[];
  steps: Text[];
  see: Text;
  why: Note;
  sea: Note;
}
export default function F182({ data, finish }: ActivityProps) {
  const d = data as { ui: Ui; labs: Lab[] };
  const w = words(d.ui);
  const [id, setId] = useState(d.labs[0].id);
  const [open, setOpen] = useState(false);
  const x = d.labs.find((l) => l.id === id) ?? d.labs[0];
  const list = (items: Text[], Tag: 'ul' | 'ol') => (
    <Tag>
      {items.map((n, i) => (
        <li key={i} style={{ marginBottom: '1mm' }}>
          <Say text={n} />
        </li>
      ))}
    </Tag>
  );
  return (
    <div>
      <Tiles
        label={w('pick')}
        value={id}
        set={(v) => {
          setId(v);
          setOpen(false);
        }}
        options={d.labs.map((l) => ({
          value: l.id,
          label: fill(l.name),
          note: l.help ? w('help') : undefined,
          art: (
            <span style={{ width: 96, background: '#fff', borderRadius: 8, padding: 4 }}>
              <LabArt kind={l.id} />
            </span>
          ),
        }))}
      />
      <p className="note">{w('safe')}</p>
      <Printable name={w('sheet', { name: fill(x.name) })} onPrint={finish}>
        <h2 style={{ marginTop: 0 }}>{fill(x.name)}</h2>
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'minmax(0,1fr) minmax(90px,58mm)',
            gap: '1rem',
            alignItems: 'start',
          }}
        >
          <div>
            <p style={{ margin: 0 }}>
              <b>{w('time')}:</b> <Say text={x.time} />
            </p>
            <p style={{ border: '2px solid #0c2b38', borderRadius: 8, padding: '0.4rem 0.7rem' }}>
              <Icon name={x.help ? 'hand' : 'person'} size={18} />{' '}
              {x.help ? (
                <>
                  <b>{w('help')}.</b> <Say text={x.help} />
                </>
              ) : (
                w('alone')
              )}
            </p>
            <h4>{w('need')}</h4>
            {list(x.needs, 'ul')}
          </div>
          <LabArt kind={x.id} />
        </div>
        <h4>{w('steps')}</h4>
        <p>{w('guess')}</p>
        {list(x.steps, 'ol')}
        <h4>{w('see')}</h4>
        <Say text={x.see} />
        <div
          style={{
            border: '1.5px solid #66757c',
            borderRadius: 8,
            height: '34mm',
            padding: '2mm',
            margin: '3mm 0',
          }}
        >
          {w('draw')}
        </div>
        <p>{w('safe')}</p>
        <div style={{ breakInside: 'avoid' }}>
          <h4>{w('why')}</h4>
          <p>
            <Say text={x.why.text} /> <Say text={x.sea.text} />
          </p>
          <Sources notes={[x.why, x.sea]} />
        </div>
      </Printable>
      <details open={open} onToggle={(e) => setOpen(e.currentTarget.open)}>
        <summary style={{ minHeight: 44, fontWeight: 700, cursor: 'pointer', paddingTop: 10 }}>
          {w('why')}
        </summary>
        <Fact note={x.why} />
        <h4>{w('sea')}</h4>
        <Fact note={x.sea} />
      </details>
    </div>
  );
}
