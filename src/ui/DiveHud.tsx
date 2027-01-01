import { Suspense, lazy, useEffect, useRef, useState, useSyncExternalStore } from 'react';
import { startAmbience, stopAmbience } from '../audio/sound';
import { CAPTAIN, creature, has, say, t, mission } from '../content';
import { SCUBA_WARNING } from '../sim/depth';
import { WEATHER } from '../sim/weather';
import { directionKey } from '../sim/sonar';
import { keepDive } from '../game/offline';
import {
  act,
  film,
  finishDive,
  giveSignal,
  leaveDive,
  onFrame,
  session,
  startPool,
  subscribeHud,
} from '../game/session';
import type { Dive } from '../game/dive';
import { padName, usePad } from '../game/pad';
import { ACTIONS, openPanel, useGame, useProfile, type Action } from '../game/store';
import { useHeight } from './height';
import { Icon } from './icons';
import { Safe } from './Safe';
import { QuestHud, SafetyStop } from './QuestHud';
import { Signal } from './Signal';
import { Button, Choice, Word, key } from './kit';

const scene = import('../world/DiveScene');
const DiveScene = lazy(() => scene.then((m) => ({ default: m.DiveScene })));

export function DiveScreen() {
  const [dive] = useState(() => session.dive);
  const [progress, setProgress] = useState(0);
  const [state, setState] = useState<'loading' | 'ready' | 'failed'>('loading');
  const [attempt, setAttempt] = useState(0);
  const settings = useGame((s) => s.settings);
  useEffect(() => {
    if (!dive) return;
    let live = true;
    scene
      .then(async (m) => {
        await m.preload(dive, (n) => live && setProgress(n));
        if (!live) return;
        setState('ready');
        // Both Ways of Exploring are kept, so that either can be chosen later with no connection.
        const files = [...new Set([...m.modelsFor(dive), 'buddy', 'submarine'])];
        keepDive(dive.site.id, [...dive.creatures.keys()], files, useGame.getState().settings.language);
      })
      .catch(() => live && setState('failed'));
    return () => {
      live = false;
    };
  }, [dive, attempt]);
  useEffect(() => {
    if (!dive || state !== 'ready') return;
    startAmbience(dive.site.sound, dive.way, WEATHER[dive.plan.weather].sound);
    return stopAmbience;
  }, [dive, state]);
  if (!dive) return null;
  if (state !== 'ready')
    return (
      <main className="loading">
        <h1>{dive.site.name}</h1>
        {state === 'loading' ? (
          <>
            <p>{t('gettingReady')}</p>
            <progress value={progress} max={1} aria-label={t('gettingReady')} />
          </>
        ) : (
          <>
            <p role="alert">{t('downloadFailed')}</p>
            <div className="row">
              <Button
                kind="main"
                onClick={() => {
                  setState('loading');
                  setAttempt((n) => n + 1);
                }}
              >
                {t('tryAgain')}
              </Button>
              <Button onClick={leaveDive}>{t('backToBoat')}</Button>
            </div>
          </>
        )}
      </main>
    );
  return (
    <main className={`dive ${dive.isSub() ? 'sub' : 'open'}`}>
      <h1 className="visually-hidden">{t('divingAt', { site: dive.site.name })}</h1>
      <Safe
        instead={
          <p role="alert" className="no-graphics">
            {t('noGraphics')}
          </p>
        }
      >
        <Suspense>
          <DiveScene dive={dive} />
        </Suspense>
      </Safe>
      <Hud dive={dive} touch={settings.tapToSwim} />
      {dive.quest && <QuestHud dive={dive} />}
      <SafetyStop />
    </main>
  );
}

const keyName = (code: string) => code.replace('Key', '').replace('Digit', '').replace('Space', '␣');

function Hud({ dive }: { dive: Dive; touch: boolean }) {
  const hud = useSyncExternalStore(subscribeHud, () => session.hud);
  const { settings, plan } = useGame();
  const pad = usePad();
  const pool = plan.extra === 'pool';
  const p = useProfile();
  const corner = useRef<HTMLDivElement>(null);
  useHeight(corner, '--corner');
  const depth = useRef<HTMLSpanElement>(null);
  const zone = useRef<HTMLSpanElement>(null);
  const pressure = useRef<HTMLSpanElement>(null);
  const air = useRef<HTMLDivElement>(null);
  const airText = useRef<HTMLSpanElement>(null);
  const needle = useRef<HTMLSpanElement>(null);
  const ring = useRef<SVGCircleElement>(null);
  const reticle = useRef<HTMLDivElement>(null);
  const target = useRef<HTMLElement>(null);
  const [mode, setMode] = useState({
    litter: false,
    robot: false,
    scooter: false,
    lights: dive.lights,
    auto: false,
    ready: true,
    returning: false,
    signal: null as string | null,
  });

  useEffect(() => {
    let wait = 0;
    return onFrame((d, dt) => {
      // These change constantly, so they are written straight to the page and never pass through React.
      if (ring.current) ring.current.style.strokeDashoffset = String(1 - d.scan.progress);
      if (reticle.current) {
        reticle.current.classList.toggle('on', d.scan.progress > 0);
        // From outside, the ring sits where the Player is aiming. Out of sight, it waits near the top.
        const at = session.aim ?? { x: 0.5, y: 0.24 };
        reticle.current.style.left = `${at.x * 100}%`;
        reticle.current.style.top = `${at.y * 100}%`;
      }
      if (needle.current) needle.current.style.transform = `translateX(${(d.active.yaw / Math.PI) * 180}px)`;
      wait -= dt;
      if (wait > 0) return;
      wait = 0.15;
      if (depth.current) depth.current.textContent = `${Math.round(d.depth).toLocaleString()} m`;
      // Each 10 metres of seawater adds about as much pressure as all the air above the sea.
      if (pressure.current)
        pressure.current.textContent = `× ${Math.round(1 + d.depth / 10.06).toLocaleString()}`;
      if (zone.current) zone.current.textContent = t(key(`zone-${d.zone}`));
      if (air.current) {
        air.current.style.setProperty('--air', String(d.air));
        air.current.classList.toggle('low', d.air < 0.2);
      }
      if (airText.current) airText.current.textContent = `${Math.round(d.air * 100)}%`;
      if (target.current)
        target.current.textContent = d.scan.creature
          ? d.scanned.has(d.scan.creature)
            ? creature(d.scan.creature).name
            : t('newCreature')
          : '';
      setMode((m) => {
        const n = {
          litter: !!d.nearLitter(),
          robot: !!d.robot,
          scooter: d.scooter,
          lights: d.lights,
          auto: d.autopilot,
          ready: d.sonarReady <= 0,
          returning: d.returning,
          signal: d.buddy?.signal ?? null,
        };
        return (Object.keys(n) as (keyof typeof n)[]).some((k) => n[k] !== m[k]) ? n : m;
      });
    });
  }, []);
  const m = p?.mission ? mission(p.mission) : undefined;
  const sub = dive.isSub();
  const tools: { a: Action; icon: string; label: string; on?: boolean; off?: boolean; before?: string }[] = [
    { a: 'sonar', icon: 'sonar', label: t(sub ? 'sonar' : 'handSonar'), off: !mode.ready },
    { a: 'photo', icon: 'camera', label: t('photo') },
    { a: 'lights', icon: 'light', label: t('lights'), on: mode.lights },
    ...(sub ? [] : [{ a: 'signal' as const, icon: 'hand', label: t('signals'), on: hud.signalMenu }]),
    ...(dive.animal || !has('F43')
      ? []
      : [
          {
            a: 'view' as const,
            icon: 'view',
            label: t(key(`view-${settings.view}`)),
            before: t('view'),
            off: mode.robot,
          },
        ]),
    { a: 'autopilot', icon: 'auto', label: t('autopilot'), on: mode.auto },
    ...(dive.way === 'snorkel' || !(mode.litter || has(sub ? 'F8' : 'F7'))
      ? []
      : [
          {
            a: 'tool' as const,
            icon: 'tool',
            label: mode.litter
              ? t('collectLitter')
              : sub
                ? t(mode.robot ? 'recallRobot' : 'launchRobot')
                : t(mode.scooter ? 'stowScooter' : 'useScooter'),
            on: mode.robot || mode.scooter || mode.litter,
          },
        ]),
  ];
  return (
    <div className="hud">
      <section className="gauges" aria-label={t('instruments')}>
        <div className="gauge">
          <small>
            <Word id="depth">{t('depth')}</Word>
          </small>
          <span ref={depth} className="big" />
          <span ref={zone} />
          {dive.way === 'scuba' && (
            <small className="limit">{t('limit', { metres: 30, warn: SCUBA_WARNING })}</small>
          )}
          {dive.way === 'submarine' && (
            <small className="limit">{t('rated', { metres: dive.opts.rating.toLocaleString() })}</small>
          )}
        </div>
        {dive.way === 'expedition' && (
          <div className="gauge">
            <small>{t('pressure')}</small>
            <span ref={pressure} className="big" />
            <small>{t('pressureNote')}</small>
          </div>
        )}
        {dive.way === 'scuba' && (
          <div className="air" ref={air}>
            <small>
              <Word id="air">{t('air')}</Word>
            </small>
            <span ref={airText} className="big" />
            <i aria-hidden="true" />
          </div>
        )}
        <div className="heading" aria-hidden="true">
          <span ref={needle}>
            {[-2, -1, 0, 1, 2].map((k) =>
              ['N', 'E', 'S', 'W'].map((n, i) => (
                <b key={`${k}${n}`} style={{ left: k * 360 + i * 90 }}>
                  {t(key(`point-${n}`))}
                </b>
              )),
            )}
          </span>
        </div>
      </section>
      {dive.site.reconstruction && <p className="label top">{t('reconstruction')}</p>}
      {pool && <PoolGuide dive={dive} />}
      {m && !pool && m.site === dive.site.id && !dive.quest && (
        <ul className="hud-goals" aria-label={say(m.title)}>
          {m.goals.map((g, i) => (
            <li key={i} className={(p!.goals[m.id]?.[i] ?? 0) >= g.count ? 'done' : ''}>
              <Word id={`goal-${g.kind}`}>{say(g.text)}</Word>
              {g.count > 1 && ` ${p!.goals[m.id]?.[i] ?? 0}/${g.count}`}
            </li>
          ))}
        </ul>
      )}
      <div className="reticle" ref={reticle} aria-hidden="true">
        <svg viewBox="0 0 100 100">
          <circle cx="50" cy="50" r="44" className="back" />
          <circle cx="50" cy="50" r="44" pathLength="1" ref={ring} className="fill" />
        </svg>
        <span>
          <Word id="creature">
            <b ref={target} />
          </Word>
        </span>
      </div>
      {hud.pinged > 0 && <SonarView key={hud.pinged} />}
      {mode.signal && (
        <div className="buddy-says">
          <Signal id={mode.signal} size={64} />
          <span>
            {t('buddy')}:{' '}
            {say(CAPTAIN.signals.find((x) => x.id === mode.signal)?.meaning ?? { easy: '', full: '' })}
          </span>
        </div>
      )}
      {hud.flash && (
        <div className="photo-note">
          {hud.flash === 'view' ? t('photoView') : t('photoOf', { name: creature(hud.flash).name })}
        </div>
      )}
      {hud.signalMenu && (
        <section className="signal-menu" aria-label={t('signals')}>
          {CAPTAIN.signals.map((s) => (
            <button key={s.id} type="button" onClick={() => giveSignal(s.id)}>
              <Signal id={s.id} size={56} />
              <b>{say(s.name)}</b>
              <small>{say(s.meaning)}</small>
            </button>
          ))}
        </section>
      )}
      {pad && !settings.oneSwitch && (
        <p className="pad-hint on-dive">
          {t('padDiveHint', { choose: padName(0, pad), menu: padName(9, pad) })}
        </p>
      )}
      <Sticks up={dive.way !== 'snorkel'} />
      <nav className="tools" aria-label={t('tools')}>
        {tools.map((x) => (
          <button
            key={x.a}
            type="button"
            className={x.on ? 'on' : ''}
            aria-pressed={x.on}
            disabled={x.off}
            onClick={() => act(x.a)}
          >
            <Icon name={x.icon} size={26} />
            <span>
              {x.before && <i className="visually-hidden">{x.before}: </i>}
              {x.label}
            </span>
            <kbd>{pad ? padName(settings.pad[x.a], pad) : keyName(settings.keys[x.a])}</kbd>
          </button>
        ))}
      </nav>
      <div className="corner" ref={corner}>
        {dive.plan.extra !== 'pool' && (
          <>
            {has('F84') && (
              <Button
                kind="quiet"
                icon={hud.filming ? 'pause' : 'film'}
                className={`btn quiet ${hud.filming ? 'filming' : ''}`}
                onClick={film}
                aria-label={t(hud.filming ? 'stopFilming' : 'filmClip')}
              />
            )}
            {has('F146') && (
              <Button
                kind="quiet"
                icon="map"
                onClick={() => openPanel('activity', 'F146')}
                aria-label={t('divePlan')}
              />
            )}
          </>
        )}
        <Button kind="quiet" icon="gear" onClick={() => openPanel('settings')} aria-label={t('settings')} />
        <Button kind="main" icon="up" onClick={finishDive} disabled={mode.returning}>
          <Word id="finish">{t(mode.returning ? 'goingUp' : 'backToBoat')}</Word>
          {pad && (
            <b className="pad-key" aria-hidden="true">
              {padName(settings.pad.finish, pad)}
            </b>
          )}
        </Button>
      </div>
    </div>
  );
}
type Guide = 'keyboard' | 'mouse' | 'touch' | 'tap' | 'gamepad' | 'switch';
const GUIDES: Guide[] = ['keyboard', 'mouse', 'touch', 'tap', 'gamepad', 'switch'];
/** A place to try every control. It opens at the guide for the way this Player seems to be playing. */
function PoolGuide({ dive }: { dive: Dive }) {
  const { settings: s } = useGame();
  const pad = usePad();
  const [chosen, setChosen] = useState<Guide | null>(null);
  const touch = typeof matchMedia !== 'undefined' && matchMedia('(pointer: coarse)').matches;
  const guide = chosen ?? (s.oneSwitch ? 'switch' : pad ? 'gamepad' : touch ? 'touch' : 'keyboard');
  // The guide names the keys and buttons that this Player has chosen.
  const names: Record<string, string> = {};
  if (guide === 'keyboard') for (const a of ACTIONS) names[a] = keyName(s.keys[a]);
  if (guide === 'gamepad') {
    for (const [a, i] of Object.entries(s.pad)) names[a] = padName(i, pad ?? 'xbox');
    names.up = padName(7, pad ?? 'xbox');
    names.down = padName(6, pad ?? 'xbox');
    names.press = padName(0, pad ?? 'xbox');
  }
  const jobs = (
    ['sonar', 'photo', 'lights', 'signal', 'autopilot', 'tool', 'view', 'finish'] as const
  ).filter((a) => names[a] && !(a === 'signal' && dive.isSub()));
  return (
    <section className="pool" aria-label={t('practicePool')}>
      <details open>
        <summary>
          <b>{t('practicePool')}</b>
        </summary>
        <p>{t('poolNote')}</p>
        <Choice
          label={t('poolWay')}
          value={dive.isSub() ? 'submarine' : 'scuba'}
          set={startPool}
          options={(['scuba', 'submarine'] as const).map((w) => ({ value: w, label: t(key(`way-${w}`)) }))}
        />
        <Choice
          label={t('controls')}
          value={guide}
          set={setChosen}
          options={GUIDES.map((g) => ({ value: g, label: t(key(`guide-${g}`)) }))}
        />
        <p>{t(key(`guide-${guide}-text`), names)}</p>
        {jobs.length > 0 && (
          <ul className="pool-keys">
            {jobs.map((a) => (
              <li key={a}>
                <b>{names[a]}</b> {t(key(`action-${a}`))}
              </li>
            ))}
          </ul>
        )}
      </details>
    </section>
  );
}

function SonarView() {
  const { echoes } = session.hud;
  const [open, setOpen] = useState(true);
  useEffect(() => {
    const id = setTimeout(() => setOpen(false), 12000);
    return () => clearTimeout(id);
  }, []);
  if (!open) return null;
  const far = Math.max(20, ...echoes.map((e) => e.distance));
  return (
    <section className="sonar" aria-label={t('sonar')}>
      <svg viewBox="-60 -60 120 120" aria-hidden="true">
        {[18, 36, 54].map((r) => (
          <circle key={r} r={r} />
        ))}
        <path d="M0 -5l4 9h-8z" className="me" />
        {echoes.map((e, i) => {
          const r = 8 + (e.distance / far) * 46;
          return (
            <circle
              key={i}
              className={`blip ${e.creature ? 'known' : ''} ${e.target ? 'target' : ''}`}
              cx={-Math.sin(e.bearing) * r}
              cy={-Math.cos(e.bearing) * r}
              r={e.target ? 5 : 3.4}
            />
          );
        })}
      </svg>
      <ul>
        {echoes.slice(0, 5).map((e, i) => (
          <li key={i}>
            <b>{e.creature ? creature(e.creature).name : t(e.target ? 'echoTarget' : 'unknownEcho')}</b>{' '}
            {t(key(`dir-${directionKey(e.bearing)}`))}, {t(key(`band-${e.band}`))}
            {e.above !== 0 && `, ${t(e.above > 0 ? 'higher' : 'deeper')}`}
          </li>
        ))}
        {!echoes.length && <li>{t('noEchoes')}</li>}
      </ul>
    </section>
  );
}

/** Two thumbs: the left moves, and dragging anywhere else looks around. */
function Sticks({ up }: { up: boolean }) {
  const knob = useRef<HTMLElement>(null);
  const start = useRef<{ id: number; x: number; y: number } | null>(null);
  const move = (x: number, y: number) => {
    const s = start.current;
    if (!s) return;
    const dx = x - s.x;
    const dy = y - s.y;
    const l = Math.max(1, Math.hypot(dx, dy) / 46);
    session.controls.stick = { x: dx / l / 46, y: -dy / l / 46 };
    if (knob.current) knob.current.style.transform = `translate(${dx / l}px, ${dy / l}px)`;
  };
  const end = () => {
    start.current = null;
    session.controls.stick = { x: 0, y: 0 };
    if (knob.current) knob.current.style.transform = '';
  };
  const hold = (v: number) => ({
    onPointerDown: (e: React.PointerEvent<HTMLButtonElement>) => {
      e.currentTarget.setPointerCapture(e.pointerId);
      session.controls.rise = v;
    },
    onPointerUp: () => {
      session.controls.rise = 0;
    },
    onPointerCancel: () => {
      session.controls.rise = 0;
    },
  });
  return (
    <div className="sticks">
      <div
        className="stick"
        aria-hidden="true"
        onPointerDown={(e) => {
          e.currentTarget.setPointerCapture(e.pointerId);
          const r = e.currentTarget.getBoundingClientRect();
          start.current = { id: e.pointerId, x: r.left + r.width / 2, y: r.top + r.height / 2 };
          move(e.clientX, e.clientY);
        }}
        onPointerMove={(e) => start.current?.id === e.pointerId && move(e.clientX, e.clientY)}
        onPointerUp={end}
        onPointerCancel={end}
      >
        <i ref={knob} />
      </div>
      {up && (
        <div className="rise">
          <button type="button" aria-label={t('swimUp')} {...hold(1)}>
            <Icon name="up" size={28} />
          </button>
          <button type="button" aria-label={t('swimDown')} {...hold(-1)}>
            <Icon name="down" size={28} />
          </button>
        </div>
      )}
    </div>
  );
}
