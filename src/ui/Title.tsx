import { useRef, useState } from 'react';
import { captain, cue, describe } from '../audio/speech';
import { CAPTAIN, PREVIEW, has, t } from '../content';
import { SaveError, importProfile, type Profile } from '../game/save';
import { addPhoto } from '../game/photos';
import {
  addProfile,
  goTo,
  notify,
  openPanel,
  putProfile,
  setSettings,
  useGame,
  chooseProfile,
} from '../game/store';
import { startPool } from '../game/session';
import { Button, PadHint, Toggle, Word } from './kit';
import { useWindow } from './window';

export function aboard(p: Profile) {
  goTo('boat');
  captain(p.dives ? CAPTAIN.lines.welcomeBack : CAPTAIN.greetings[0], true);
}
export async function importFile(file: File | undefined) {
  if (!file) return;
  try {
    if (file.size > 12_000_000) throw new SaveError('large');
    const { profile, photos } = importProfile(await file.text());
    const p = putProfile(profile);
    for (const x of photos) await addPhoto(p.id, x).catch(() => undefined);
    notify('info', 'importDone');
  } catch (e) {
    notify('info', `import-${e instanceof SaveError ? e.reason : 'broken'}`);
  }
}
export function ImportButton() {
  const input = useRef<HTMLInputElement>(null);
  return (
    <>
      <Button kind="quiet" onClick={() => input.current?.click()}>
        {t('importProfile')}
      </Button>
      <input
        ref={input}
        type="file"
        accept="application/json,.json"
        hidden
        onChange={(e) => {
          void importFile(e.target.files?.[0]);
          e.target.value = '';
        }}
      />
    </>
  );
}

const MONTH = 30 * 86_400_000;
/** A Profile with real progress and no backup in the last month. Progress is only kept on this device. */
export const needsBackup = (p: Profile, now = Date.now()) =>
  p.dives >= 3 && (!p.exported || now - p.exported > MONTH);

export function Title() {
  const { profiles, settings: s, storageOk } = useGame();
  const card = useRef<HTMLDivElement>(null);
  const win = useWindow(card, 'title');
  const [name, setName] = useState('');
  const [asked, setAdding] = useState(false);
  const unsaved = profiles.find((p) => needsBackup(p));
  const adding = asked || profiles.length === 0;
  return (
    <main className="title">
      <div ref={card} className={`title-card ${win.className}`} style={win.style}>
        <div className="title-bar" {...win.bar}>
          <h1>deepwonder</h1>
          {win.tools && <div className="title-tools">{win.tools}</div>}
        </div>
        <div className="title-body">
          <p className="lead">
            {t('tagline')} {PREVIEW && <span className="label">{t('preview')}</span>}
          </p>
          {profiles.length > 0 && !adding && (
            <>
              <h2>{t('whoIsDiving')}</h2>
              <ul className="who">
                {profiles.map((p) => (
                  <li key={p.id}>
                    <Button
                      kind="main"
                      icon="person"
                      onClick={() => {
                        chooseProfile(p.id);
                        aboard(p);
                      }}
                    >
                      {p.name}
                    </Button>
                  </li>
                ))}
                <li>
                  <Button kind="quiet" onClick={() => setAdding(true)}>
                    {t('newProfile')}
                  </Button>
                </li>
              </ul>
              {unsaved && (
                <p className="reminder">
                  <button type="button" onClick={() => openPanel('grownups')}>
                    {t('backupReminder', { name: unsaved.name })}
                  </button>
                </p>
              )}
            </>
          )}
          {adding && (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                aboard(addProfile(name.trim() || t('explorer')));
              }}
            >
              <label htmlFor="nick">{t('nickname')}</label>
              <div className="nick-row">
                <input
                  id="nick"
                  value={name}
                  maxLength={20}
                  autoComplete="off"
                  onChange={(e) => setName(e.target.value)}
                  aria-describedby="nick-note"
                />
                <button type="submit" className="btn main big-one">
                  <Word id="boat">{t('goAboard')}</Word>
                </button>
                {profiles.length > 0 && <Button onClick={() => setAdding(false)}>{t('cancel')}</Button>}
              </div>
              <small id="nick-note">{t('nicknameNote')}</small>
            </form>
          )}
          {!storageOk && <p role="alert">{t('storageOff')}</p>}
          <div className="title-toggles">
            <Toggle
              label={t('describe')}
              note={t('describeNote')}
              on={s.describe}
              set={(v) => {
                setSettings({ describe: v });
                setTimeout(() => describe([cue(v ? 'describeOn' : 'describeOff'), cue('title')]), 60);
              }}
            />
            <Toggle
              label={t('calmMode')}
              note={t('calmNote')}
              on={s.calm}
              set={(calm) => setSettings({ calm })}
            />
            {has('F198') && (
              <Toggle
                label={t('quietMode')}
                note={t('quietNote')}
                on={s.quiet}
                set={(quiet) => setSettings({ quiet })}
              />
            )}
            {has('F192') && (
              <Toggle
                label={t('oneSwitch')}
                note={t('oneSwitchNote')}
                on={s.oneSwitch}
                set={(oneSwitch) => setSettings({ oneSwitch })}
              />
            )}
          </div>
          <PadHint />
          <nav aria-label={t('more')} className="row wrap">
            <Button icon="gear" onClick={() => openPanel('settings')}>
              {t('settings')}
            </Button>
            {has('F200') && (
              <Button icon="compass" onClick={() => startPool()}>
                {t('practicePool')}
              </Button>
            )}
            <ImportButton />
            <Button kind="quiet" icon="person2" onClick={() => openPanel('grownups')}>
              {t('forGrownups')}
            </Button>
            <span className="title-links">
              <a href="how-it-works/">{t('howItWorks')}</a> <a href="creatures/">{t('allCreatures')}</a>{' '}
              <a href="dive-sites/">{t('allSites')}</a>
            </span>
          </nav>
        </div>
        {win.grip}
      </div>
    </main>
  );
}
