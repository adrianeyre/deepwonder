import { useEffect, useState } from 'react';
import { hush } from '../audio/speech';
import { CHECKED_LANGUAGES, LANGUAGES, has, t, type Language } from '../content';
import {
  ACTIONS,
  DEFAULT_KEYS,
  DEFAULT_PAD,
  setSettings,
  useGame,
  type Action,
  type Quality,
} from '../game/store';
import { isMoved, resetWindows, useWindows } from '../game/windows';
import { FIXED_BUTTONS, findPad, listening, padName, usePad } from '../game/pad';
import { VIEWS, type ViewName } from '../world/views';
import { LevelChoice } from './Logbook';
import { Button, Choice, Panel, Slider, Toggle, key } from './kit';

export function Settings() {
  const s = useGame((g) => g.settings);
  const set = setSettings;
  const moved = useWindows(isMoved);
  return (
    <Panel title={t('settings')} wide>
      <h3>{t('playing')}</h3>
      <div className="settings-grid">
        <Toggle label={t('calmMode')} note={t('calmNote')} on={s.calm} set={(calm) => set({ calm })} />
        <Toggle
          label={t('airLimit')}
          note={t('airLimitNote')}
          on={s.airLimit}
          set={(airLimit) => set({ airLimit })}
        />
        {has('F55') && (
          <Toggle
            label={t('safetyStop')}
            note={t('safetyStopNote')}
            on={s.safetyStop}
            set={(safetyStop) => set({ safetyStop })}
          />
        )}
        <Toggle
          label={t('tapToSwim')}
          note={t('tapToSwimNote')}
          on={s.tapToSwim}
          set={(tapToSwim) => set({ tapToSwim })}
        />
        <Slider
          label={t('scanTime')}
          min={0.5}
          max={2}
          step={0.25}
          value={s.scanTime}
          show={t('seconds', { n: s.scanTime * 3 })}
          set={(scanTime) => set({ scanTime })}
        />
        <Slider
          label={t('lookSpeed')}
          min={0.3}
          max={2}
          value={s.lookSpeed}
          show={`${Math.round(s.lookSpeed * 100)}%`}
          set={(lookSpeed) => set({ lookSpeed })}
        />
      </div>
      <p className="note">{t('zoomNote')}</p>
      <h3>{t('readingAndHearing')}</h3>
      <div className="settings-grid">
        <LevelChoice />
        {CHECKED_LANGUAGES.length > 1 && (
          <Choice
            label={t('language')}
            value={s.language}
            set={(language: Language) => set({ language })}
            options={CHECKED_LANGUAGES.map((value) => ({ value, label: LANGUAGES[value] }))}
          />
        )}
        <Toggle
          label={t('narration')}
          on={s.narration}
          set={(narration) => {
            set({ narration });
            // Whatever is being said stops too.
            if (!narration) hush();
          }}
        />
        <Toggle label={t('captions')} on={s.captions} set={(captions) => set({ captions })} />
        <Slider
          label={t('captionSize')}
          min={0.8}
          max={2}
          step={0.1}
          value={s.captionSize}
          show={`${Math.round(s.captionSize * 100)}%`}
          set={(captionSize) => set({ captionSize })}
        />
        <Slider
          label={t('textSize')}
          min={0.9}
          max={1.6}
          step={0.1}
          value={s.textSize}
          show={`${Math.round(s.textSize * 100)}%`}
          set={(textSize) => set({ textSize })}
        />
        <Toggle
          label={t('readableFont')}
          note={t('readableFontNote')}
          on={s.readableFont}
          set={(readableFont) => set({ readableFont })}
        />
        {has('F197') && (
          <Toggle
            label={t('symbols')}
            note={`${t('symbolsNote')} ${t('symbolsReview')}`}
            on={s.symbols}
            set={(symbols) => set({ symbols })}
          />
        )}
        <Toggle
          label={t('describe')}
          note={t('describeNote')}
          on={s.describe}
          set={(describe) => set({ describe })}
        />
      </div>
      <h3>{t('sound')}</h3>
      <div className="settings-grid">
        {has('F198') && (
          <Toggle label={t('quietMode')} note={t('quietNote')} on={s.quiet} set={(quiet) => set({ quiet })} />
        )}
        {(['speech', 'music', 'effects'] as const).map((k) => (
          <Slider
            key={k}
            label={t(key(`volume-${k}`))}
            value={s[k]}
            show={`${Math.round(s[k] * 100)}%`}
            set={(v) => set({ [k]: v })}
          />
        ))}
      </div>
      <h3>{t('picture')}</h3>
      <div className="settings-grid">
        <Choice
          label={t('quality')}
          value={s.quality}
          set={(quality: Quality) => set({ quality })}
          options={(['auto', 'low', 'medium', 'high'] as const).map((v) => ({
            value: v,
            label: t(key(`quality-${v}`)),
          }))}
        />
        {has('F43') && (
          <Choice
            label={t('view')}
            value={s.view}
            set={(view: ViewName) => set({ view })}
            options={VIEWS.map((v) => ({ value: v, label: t(key(`view-${v}`)) }))}
          />
        )}
        <Choice
          label={t('motion')}
          value={s.motion}
          set={(motion: 'auto' | 'reduce' | 'full') => set({ motion })}
          options={(['auto', 'reduce', 'full'] as const).map((v) => ({
            value: v,
            label: t(key(`motion-${v}`)),
          }))}
        />
      </div>
      {has('F43') && <p className="note">{t('viewNote')}</p>}
      {moved && (
        <p>
          <Button icon="again" onClick={resetWindows}>
            {t('windowsReset')}
          </Button>
        </p>
      )}
      <h3>{t('controls')}</h3>
      {has('F192') && (
        <div className="settings-grid">
          <Toggle
            label={t('oneSwitch')}
            note={t('oneSwitchNote')}
            on={s.oneSwitch}
            set={(oneSwitch) => set({ oneSwitch })}
          />
          <Slider
            label={t('switchSpeed')}
            min={0.6}
            max={4}
            step={0.2}
            value={s.switchSpeed}
            show={t('seconds', { n: s.switchSpeed })}
            set={(switchSpeed) => set({ switchSpeed })}
          />
        </div>
      )}
      {s.oneSwitch && <SwitchKey />}
      <Keys />
      {has('F193') && <PadButtons />}
    </Panel>
  );
}

const keyLabel = (code: string) =>
  code === 'Space' ? t('keySpace') : code.replace(/^(Key|Digit)/, '').replace(/([a-z])([A-Z0-9])/g, '$1 $2');
/** While a page waits for a key or button, nothing else may use the press. It stops waiting by itself. */
function useWaiting(on: boolean, stop: () => void) {
  useEffect(() => {
    if (!on) return;
    listening.on = true;
    const id = setTimeout(stop, 8000);
    return () => {
      listening.on = false;
      clearTimeout(id);
    };
    // Only the start of the wait matters. A new "stop" must not begin it again.
    // oxlint-disable-next-line react/exhaustive-deps
  }, [on]);
}

/** Any key can be the switch, because switch boxes do not all send Space. */
function SwitchKey() {
  const code = useGame((g) => g.settings.switchKey);
  const [wait, setWait] = useState(false);
  useWaiting(wait, () => setWait(false));
  useEffect(() => {
    if (!wait) return;
    const f = (e: KeyboardEvent) => {
      e.preventDefault();
      e.stopPropagation();
      // These keys have to keep working for whoever is helping.
      if (!['Escape', 'Tab'].includes(e.code) && e.code) setSettings({ switchKey: e.code });
      setWait(false);
    };
    window.addEventListener('keydown', f, true);
    return () => window.removeEventListener('keydown', f, true);
  }, [wait]);
  return (
    <div className="row wrap">
      <Button onClick={() => setWait(true)}>
        {wait ? t('pressAKey') : t('switchKey', { key: keyLabel(code) })}
      </Button>
      <small>{t('switchKeyNote')}</small>
    </div>
  );
}

function Keys() {
  const keys = useGame((g) => g.settings.keys);
  const [wait, setWait] = useState<Action | null>(null);
  useWaiting(!!wait, () => setWait(null));
  useEffect(() => {
    if (!wait) return;
    const f = (e: KeyboardEvent) => {
      e.preventDefault();
      e.stopPropagation();
      if (e.code !== 'Escape' && !e.code.startsWith('Arrow') && e.code !== 'Tab') {
        // Two actions never share a key: the other one takes the old key.
        const other = ACTIONS.find((a) => keys[a] === e.code && a !== wait);
        setSettings({ keys: { ...keys, [wait]: e.code, ...(other ? { [other]: keys[wait] } : {}) } });
      }
      setWait(null);
    };
    window.addEventListener('keydown', f, true);
    return () => window.removeEventListener('keydown', f, true);
  }, [wait, keys]);
  return (
    <details>
      <summary>{t('changeKeys')}</summary>
      <p>{t('changeKeysNote')}</p>
      <ul className="keys">
        {ACTIONS.filter((a) => a !== 'view' || has('F43')).map((a) => (
          <li key={a}>
            <span>{t(key(`action-${a}`))}</span>
            <button
              type="button"
              className="btn"
              onClick={() => setWait(a)}
              aria-label={`${t(key(`action-${a}`))}: ${keys[a].replace('Key', '')}`}
            >
              {wait === a ? t('pressAKey') : keys[a].replace('Key', '')}
            </button>
          </li>
        ))}
      </ul>
      <Button onClick={() => setSettings({ keys: DEFAULT_KEYS })}>{t('resetKeys')}</Button>
    </details>
  );
}
function PadButtons() {
  const pad = useGame((g) => g.settings.pad);
  const kind = usePad() ?? 'xbox';
  const [wait, setWait] = useState<string | null>(null);
  useWaiting(!!wait, () => setWait(null));
  useEffect(() => {
    if (!wait) return;
    let id = 0;
    let armed = false;
    const poll = () => {
      const i = findPad()?.buttons.findIndex((b, n) => b.pressed && !FIXED_BUTTONS.includes(n)) ?? -1;
      if (i < 0) armed = true;
      else if (armed) {
        const other = Object.keys(pad).find((a) => pad[a] === i && a !== wait);
        setSettings({ pad: { ...pad, [wait]: i, ...(other ? { [other]: pad[wait] } : {}) } });
        setWait(null);
        return;
      }
      id = requestAnimationFrame(poll);
    };
    id = requestAnimationFrame(poll);
    return () => cancelAnimationFrame(id);
  }, [wait, pad]);
  return (
    <details>
      <summary>{t('changeButtons')}</summary>
      <p>{t('changeButtonsNote')}</p>
      <p>{t('padFixed', { up: padName(7, kind), down: padName(6, kind), menu: padName(9, kind) })}</p>
      <ul className="keys">
        {Object.keys(DEFAULT_PAD).map((a) => (
          <li key={a}>
            <span>{t(key(`action-${a}`))}</span>
            <button
              type="button"
              className="btn"
              onClick={() => setWait(wait === a ? null : a)}
              aria-label={`${t(key(`action-${a}`))}: ${wait === a ? t('pressAButton') : padName(pad[a], kind)}`}
            >
              {wait === a ? t('pressAButton') : padName(pad[a], kind)}
            </button>
          </li>
        ))}
      </ul>
      <Button onClick={() => setSettings({ pad: DEFAULT_PAD })}>{t('resetKeys')}</Button>
    </details>
  );
}
