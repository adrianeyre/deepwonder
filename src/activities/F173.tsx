import { useState } from 'react';
import { SITES, site as siteOf } from '../content';
import { Choice, Dropdown, Printable, Say, type ActivityProps } from './kit';
import { PicturePicker, usePictures, words, type Ui } from './D-shared';
import { SiteScene } from './D-scene';

interface Data {
  ui: Ui;
  cards: Record<string, { decor: string; stars: string[] }>;
}
export default function F173({ data, finish }: ActivityProps) {
  const d = data as Data;
  const w = words(d.ui);
  const [id, setId] = useState('reef');
  const [kind, setKind] = useState<'scene' | 'photo'>('scene');
  const [pick, setPick] = useState<string | null>(null);
  const photos = usePictures(false);
  const s = siteOf(id);
  const card = d.cards[id];
  const photo = kind === 'photo' ? photos?.find((p) => p.key === pick) : undefined;
  return (
    <div>
      <div className="row wrap" style={{ alignItems: 'end' }}>
        <Dropdown
          label={w('site')}
          value={id}
          set={setId}
          options={SITES.map((x) => ({ value: x.id, label: x.name }))}
        />
        <Choice
          label={w('pic')}
          value={kind}
          set={setKind}
          options={[
            { value: 'scene', label: w('scene') },
            { value: 'photo', label: w('photo') },
          ]}
        />
      </div>
      {kind === 'photo' &&
        (photos?.length ? (
          <PicturePicker
            label={w('which')}
            list={photos}
            value={pick}
            set={(k) => {
              setPick(k);
              const at = photos.find((p) => p.key === k)?.photo?.site;
              if (at && siteOf(at)) setId(at);
            }}
          />
        ) : (
          <p className="note">{w('none')}</p>
        ))}
      <p>{w('how')}</p>
      <p className="note">{w('lines')}</p>
      <Printable name={w('sheet', { site: s.name })} onPrint={finish}>
        <div
          style={{
            width: '148mm',
            maxWidth: '100%',
            margin: '0 auto',
            border: '1px solid #000',
            color: '#0c2b38',
          }}
        >
          <div
            style={{
              position: 'relative',
              aspectRatio: '148 / 105',
              overflow: 'hidden',
              borderBottom: '2px dotted #000',
            }}
          >
            {photo ? (
              <img
                src={photo.src}
                alt={photo.name}
                style={{ width: '100%', height: '100%', objectFit: 'cover', display: 'block' }}
              />
            ) : (
              <SiteScene kind={card.decor} stars={card.stars} label={w('front', { site: s.name })} />
            )}
            <div
              style={{
                position: 'absolute',
                left: '4%',
                bottom: '5%',
                maxWidth: '78%',
                background: '#fbf6ea',
                border: '3px solid #0c2b38',
                borderRadius: 10,
                padding: '0.3rem 1rem 0.45rem',
                rotate: '-2deg',
              }}
            >
              <span style={{ fontWeight: 700, fontSize: '0.95rem' }}>{w('greet')}</span>
              <br />
              <b style={{ font: '800 clamp(1.1rem,3.6vw,1.75rem)/1.1 var(--head)' }}>{s.name}</b>
              <br />
              <span style={{ fontSize: '0.875rem' }}>{s.place}</span>
            </div>
          </div>
          {/* Upside down on the sheet, so that it is the right way up after the fold. */}
          <div
            style={{
              aspectRatio: '148 / 105',
              rotate: '180deg',
              display: 'grid',
              gridTemplateColumns: '1.15fr 1fr',
              padding: '4%',
              gap: '4%',
              background: '#fff',
            }}
          >
            <div
              style={{
                borderRight: '2px solid #0c2b38',
                paddingRight: '5%',
                display: 'flex',
                flexDirection: 'column',
              }}
            >
              <span>{w('dear')}</span>
              {[0, 1, 2, 3, 4, 5].map((i) => (
                <span key={i} style={{ flex: 1, borderBottom: '1px solid #66757c' }} />
              ))}
              <span style={{ fontSize: '0.8rem', marginTop: 8, lineHeight: 1.25 }}>
                <b>{w('made')}</b>: <Say text={s.about} />
              </span>
            </div>
            <div style={{ display: 'flex', flexDirection: 'column' }}>
              <span
                style={{
                  alignSelf: 'end',
                  width: '34%',
                  aspectRatio: '5 / 6',
                  border: '2px dashed #66757c',
                  display: 'grid',
                  placeItems: 'center',
                  fontSize: '0.8rem',
                }}
              >
                {w('stamp')}
              </span>
              {[0, 1, 2, 3].map((i) => (
                <span key={i} style={{ flex: 1, borderBottom: '1px solid #66757c' }} />
              ))}
            </div>
          </div>
        </div>
      </Printable>
    </div>
  );
}
