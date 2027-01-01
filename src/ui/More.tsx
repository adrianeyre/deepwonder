import { useEffect, useState } from 'react';
import assetsJson from '../../content/assets.json';
import { captain } from '../audio/speech';
import { CAPTAIN, SITES, SOURCES, PREVIEW, CREATURES, creature, has, reviewed, t } from '../content';
import { forgetSite, savedSites } from '../game/offline';
import { listPhotos, removeAllPhotos, removePhoto, storageUse } from '../game/photos';
import { exportProfile, type Photo } from '../game/save';
import { usePad } from '../game/pad';
import { deleteProfile, openPanel, useGame, useProfile } from '../game/store';
import { ImportButton } from './Title';
import { Icon } from './icons';
import { Button, Panel, key } from './kit';

/** Pictures of the Avatar are taken on the Boat, and the others on a Dive. */
export const photoName = (x: Photo) =>
  x.creature ? creature(x.creature)?.name : t(x.site === 'boat' ? 'avatarPhoto' : 'photoView');

/** The button that was pressed has gone, so the safe answer to the question takes the focus. */
const focusLast = (e: HTMLElement | null) => e?.querySelector<HTMLElement>('button:last-child')?.focus();
export function Photos() {
  const p = useProfile()!;
  const [list, setList] = useState<Photo[] | null>(null);
  const [full, setFull] = useState(false);
  const [asking, setAsking] = useState<string | null>(null);
  const load = () => void listPhotos(p.id).then(setList);
  useEffect(() => {
    void listPhotos(p.id).then(setList);
    void storageUse().then((s) => setFull(!!s?.nearlyFull));
  }, [p.id]);
  return (
    <Panel title={t('photos')} wide>
      {full && <p role="alert">{t('storageNearlyFull')}</p>}
      <p>{t('photosNote')}</p>
      {list?.length === 0 && (
        <div className="empty">
          <Icon name="camera" size={44} />
          <p>{t('noPhotos')}</p>
        </div>
      )}
      <ul className="photos">
        {list?.map((x) => (
          <li key={x.id}>
            <img src={x.image} alt={photoName(x)} />
            <span>
              {photoName(x)}
              {x.site !== 'boat' && ` · ${x.depth} m`}
            </span>
            {/* A photo cannot be brought back, so one stray tap never deletes it. */}
            {asking === x.id ? (
              <div ref={focusLast} className="row wrap" role="group" aria-label={t('deletePhoto')}>
                <Button
                  kind="danger"
                  onClick={() => {
                    setAsking(null);
                    void removePhoto(p.id, x.id).then(load);
                  }}
                >
                  {t('deleteYes')}
                </Button>
                <Button onClick={() => setAsking(null)}>{t('keep')}</Button>
              </div>
            ) : (
              <Button icon="bin" kind="quiet" aria-label={t('deletePhoto')} onClick={() => setAsking(x.id)} />
            )}
          </li>
        ))}
      </ul>
      <div className="row wrap">
        {['F156', 'F174', 'F175', 'F171', 'F173'].filter(has).map((a) => (
          <Button key={a} onClick={() => openPanel('activity', a)}>
            {t(key(`use-${a}`))}
          </Button>
        ))}
      </div>
    </Panel>
  );
}

/** A simple question that keeps younger children out of the pages for Grown-ups. It is not a security check. */
export function GrownupGate({ children }: { children: React.ReactNode }) {
  const [q] = useState(() => [6 + Math.floor(Math.random() * 4), 7 + Math.floor(Math.random() * 6)]);
  const [ok, setOk] = useState(false);
  // Nobody can type with one switch or a gamepad, so the numbers become buttons.
  const oneSwitch = useGame((s) => s.settings.oneSwitch);
  const pad = usePad();
  const [v, setV] = useState('');
  const [wrong, setWrong] = useState(false);
  if (ok) return children;
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        if (Number(v) === q[0] * q[1]) setOk(true);
        else {
          setV('');
          setWrong(true);
        }
      }}
    >
      <label htmlFor="gate">{t('gate', { a: q[0], b: q[1] })}</label>
      <div className="row">
        <input
          id="gate"
          inputMode="numeric"
          aria-describedby="gate-again"
          aria-invalid={wrong}
          autoComplete="off"
          value={v}
          onChange={(e) => setV(e.target.value)}
        />
        <button className="btn main" type="submit">
          {t('continue')}
        </button>
      </div>
      {(oneSwitch || pad) && (
        <div className="row wrap" role="group" aria-label={t('numbers')}>
          {[1, 2, 3, 4, 5, 6, 7, 8, 9, 0].map((n) => (
            <Button key={n} onClick={() => setV((x) => `${x}${n}`.slice(0, 4))}>
              {n}
            </Button>
          ))}
          <Button onClick={() => setV('')}>{t('clear')}</Button>
        </div>
      )}
      <p id="gate-again" className="problem" aria-live="polite">
        {wrong && t('gateAgain')}
      </p>
    </form>
  );
}
export function save(name: string, text: string, type = 'application/json') {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([text], { type }));
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 5000);
}

export function Grownups() {
  const profiles = useGame((s) => s.profiles);
  const [asking, setAsking] = useState<string | null>(null);
  const [saved, setSaved] = useState<string[]>([]);
  const [use, setUse] = useState<number | null>(null);
  const look = () => {
    void savedSites().then(setSaved);
    void storageUse().then((s) => setUse(s ? s.used / 1e6 : null));
  };
  useEffect(look, []);
  return (
    <Panel title={t('forGrownups')} wide>
      {PREVIEW && <p className="note">{t('previewNote')}</p>}
      {!PREVIEW && !CREATURES.every((c) => reviewed(c.id)) && <p className="note">{t('factsReview')}</p>}
      <div className="row wrap">
        <Button onClick={() => openPanel('policy', 'privacy')}>{t('privacyPolicy')}</Button>
        <Button onClick={() => openPanel('credits')}>{t('credits')}</Button>
        <Button onClick={() => openPanel('sources')}>{t('sources')}</Button>
        {has('F38') && <Button onClick={() => openPanel('activity', 'F38')}>{t('grownupSummary')}</Button>}
        {has('F97') && <Button onClick={() => openPanel('activity', 'F97')}>{t('classroom')}</Button>}
      </div>
      <h3>{t('profilesAndBackups')}</h3>
      <p>{t('backupNote')}</p>
      <GrownupGate>
        <ul className="plain">
          {profiles.map((p) => (
            <li key={p.id} className="entry row wrap">
              <b>{p.name}</b>
              <small>
                {p.exported
                  ? t('lastBackup', { date: new Date(p.exported).toLocaleDateString() })
                  : t('neverBackedUp')}
              </small>
              <Button
                onClick={() => {
                  void listPhotos(p.id).then((photos) => {
                    save(
                      `deepwonder-${p.name.replace(/[^\p{L}\p{N}-]+/gu, '-')}.json`,
                      exportProfile(p, photos),
                    );
                    useGame.setState((s) => ({
                      profiles: s.profiles.map((x) => (x.id === p.id ? { ...x, exported: Date.now() } : x)),
                    }));
                  });
                }}
              >
                {t('exportProfile')}
              </Button>
              {asking === p.id ? (
                <>
                  <span role="alert">{t('deleteSure', { name: p.name })}</span>
                  <Button
                    kind="danger"
                    onClick={() => {
                      void removeAllPhotos(p.id);
                      void import('../activities/D-clips').then((m) => m.removeAllClips(p.id));
                      deleteProfile(p.id);
                      setAsking(null);
                    }}
                  >
                    {t('deleteYes')}
                  </Button>
                  <Button kind="main" onClick={() => setAsking(null)}>
                    {t('keep')}
                  </Button>
                </>
              ) : (
                <Button kind="quiet" icon="bin" onClick={() => setAsking(p.id)}>
                  {t('deleteProfile')}
                </Button>
              )}
            </li>
          ))}
        </ul>
        <ImportButton />
      </GrownupGate>
      <h3>{t('offlinePlay')}</h3>
      <p>
        {t('offlineNote')} {use !== null && t('spaceUsed', { mb: Math.round(use) })}
      </p>
      <ul className="plain">
        {SITES.filter((s) => saved.includes(s.id)).map((s) => (
          <li key={s.id} className="row">
            {s.name}{' '}
            <Button kind="quiet" icon="bin" onClick={() => void forgetSite(s.id).then(look)}>
              {t('freeSpace')}
            </Button>
          </li>
        ))}
      </ul>
    </Panel>
  );
}
export function Credits() {
  const seen = new Map<string, (typeof assetsJson)[number]>();
  for (const a of assetsJson) seen.set(`${a.title}|${a.author}|${a.source}`, a);
  return (
    <Panel title={t('credits')} wide back={() => openPanel('grownups')}>
      <p>{t('creditsNote')}</p>
      <p>
        <a href="licences/apache-2.0.txt">Apache 2.0</a> · <a href="licences/ofl-1.1.txt">SIL OFL 1.1</a>
      </p>
      <ul className="credits">
        {[...seen.values()].map((a, i) => (
          <li key={i}>
            <b>{a.title}</b> · {a.author} · {a.licence}{' '}
            {/^https?:/.test(a.source) && (
              <a href={a.source} target="_blank" rel="noopener noreferrer">
                {t('source')}
              </a>
            )}
            {'changes' in a && a.changes ? ` · ${a.changes}` : ''}
          </li>
        ))}
      </ul>
    </Panel>
  );
}
export function Sources() {
  return (
    <Panel title={t('sources')} wide back={() => openPanel('grownups')}>
      <p>{t('sourcesNote')}</p>
      <ul className="credits">
        {Object.entries(SOURCES).map(([id, s]) => (
          <li key={id}>
            <a href={s.url} target="_blank" rel="noopener noreferrer">
              {s.title}
            </a>{' '}
            · {s.publisher}
          </li>
        ))}
      </ul>
    </Panel>
  );
}
export const farewell = () => captain(CAPTAIN.lines.bedtime);
