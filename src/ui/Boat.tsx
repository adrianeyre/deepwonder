import { useEffect, useRef, useState } from 'react';
import mapData from '../../content/map.json';
import { captain, hush, loadPack } from '../audio/speech';
import { startAmbience, stopAmbience } from '../audio/sound';
import { changes } from '../game/presence';
import {
  CAPTAIN,
  SITES,
  creature,
  creaturesAt,
  has,
  mission,
  say,
  site as siteOf,
  t,
  type Site,
} from '../content';
import { lesson } from '../game/lesson';
import { depthRating, isOpen, missionOpen, nextUpgrade, rankOf, totalPoints } from '../game/progress';
import {
  openPanel,
  setPlan,
  updateProfile,
  useGame,
  useProfile,
  type DivePlan,
  type Season,
  type Time,
  type Way,
  type Weather,
} from '../game/store';
import type { Profile } from '../game/save';
import { session, startDive, startPool } from '../game/session';
import { MISSIONS } from '../content';
import { ACTIVITIES } from '../activities';
import { isReady, savedSites } from '../game/offline';
import { useHeight } from './height';
import { Icon } from './icons';
import { earnedName } from './Locker';
import { Source } from './Logbook';
import { usePhone } from './phone';
import { Button, Choice, PadHint, Panel, ReadButton, Say, Word, key } from './kit';

export function Boat() {
  const p = useProfile();
  const plan = useGame((s) => s.plan);
  const phone = usePhone();
  const deck = useRef<HTMLElement>(null);
  useHeight(deck, '--deck', !!p);
  useEffect(() => {
    startAmbience('boat', null);
    return stopAmbience;
  }, []);
  if (!p) return null;
  const m = p.mission ? mission(p.mission) : undefined;
  const next = nextUpgrade(p);
  return (
    <main className="boat">
      <header className="boat-top">
        <div className="who-card">
          <b>{p.name}</b>
          <span>{t(key(`rank-${rankOf(p)}`))}</span>
        </div>
        {next && (
          <div className="next-up">
            <span>
              {t('nextUpgrade')}: <b>{t(key(`upgrade-${next.id}`))}</b>
            </span>
            <progress max={next.points} value={totalPoints(p)} aria-label={t('nextUpgrade')} />
            <small>
              {totalPoints(p)}/{next.points}
            </small>
          </div>
        )}
        <Button kind="quiet" icon="gear" onClick={() => openPanel('settings')}>
          {t('settings')}
        </Button>
        <Button
          kind="quiet"
          icon="person"
          onClick={() => {
            hush();
            useGame.setState({ screen: 'title', panel: null });
          }}
        >
          {t('changeProfile')}
        </Button>
      </header>
      {phone && has('F199') && (
        <section className="phone-note">
          <h2>{t('phoneTitle')}</h2>
          <p>{t('phoneNote')}</p>
          <div className="row wrap">
            <Button kind="main" icon="book" onClick={() => openPanel('logbook')}>
              {t('logbook')}
            </Button>
            <Button kind="main" icon="flask" onClick={() => openPanel('activities')}>
              {t('activities')}
            </Button>
          </div>
        </section>
      )}
      <PadHint />
      <section className="boat-main">
        <h1 className="visually-hidden">{t('onTheBoat')}</h1>
        <div className="next-dive">
          <p className="eyebrow">
            <Word id={m ? 'mission' : 'explore'}>{m ? t('currentMission') : t('freeExploration')}</Word>
          </p>
          <h2>{m ? <Say text={m.title} /> : siteOf(plan.site).name}</h2>
          {m && (
            <ul className="goals">
              {m.goals.map((g, i) => (
                <li key={i} className={(p.goals[m.id]?.[i] ?? 0) >= g.count ? 'done' : ''}>
                  <Word id={`goal-${g.kind}`}>
                    <Say text={g.text} />
                  </Word>
                  {g.count > 1 && ` (${p.goals[m.id]?.[i] ?? 0}/${g.count})`}
                </li>
              ))}
            </ul>
          )}
          <div className="row wrap">
            <Button
              kind="main"
              icon="down"
              className="btn main big-one"
              onClick={() => openPanel('plan', m?.site ?? plan.site)}
            >
              <Word id="dive">{t('planDive')}</Word>
            </Button>
            {has('F200') && (
              <Button kind="quiet" icon="compass" onClick={() => startPool()}>
                {t('practicePool')}
              </Button>
            )}
            {m && (
              <Button kind="quiet" onClick={() => updateProfile(() => ({ mission: null }))}>
                {t('putMissionDown')}
              </Button>
            )}
          </div>
        </div>
        {has('F43') && p.fresh.length > 0 && <Fresh list={p.fresh} />}
      </section>
      <nav ref={deck} className="deck" aria-label={t('onTheBoat')}>
        {(
          [
            ['map', 'map', 'worldMap'],
            ['missions', 'flag', 'missions'],
            ['logbook', 'book', 'logbook'],
            ['activities', 'flask', 'activities'],
            ['awards', 'star', 'awards'],
            ['locker', 'shirt', 'locker'],
            ['photos', 'camera', 'photos'],
          ] as const
        )
          .filter(
            ([panel]) =>
              (panel !== 'activities' || ACTIVITIES.length > 0) && (panel !== 'locker' || has('F43')),
          )
          .map(([panel, icon, label]) => (
            <button key={panel} type="button" onClick={() => openPanel(panel)}>
              <Icon name={icon} size={30} />
              <span>{t(label)}</span>
            </button>
          ))}
      </nav>
    </main>
  );
}

/** Says calmly, and only on the Boat, that something new is in the Locker. A new Player is offered an Avatar. */
function Fresh({ list }: { list: string[] }) {
  const items = list.filter((x) => x !== 'avatar');
  const first = list.includes('avatar');
  return (
    <section className="fresh" role="status">
      <p>
        <b>{t(first ? 'chooseAvatar' : 'newInLocker')}</b>{' '}
        {!first && items.slice(0, 3).map(earnedName).join(', ')}
        {!first && items.length > 3 && ` ${t('andMore', { n: items.length - 3 })}`}
      </p>
      <div className="row">
        <Button icon="shirt" onClick={() => openPanel('locker')}>
          {t(first ? 'chooseNow' : 'openLocker')}
        </Button>
        <Button kind="quiet" onClick={() => updateProfile(() => ({ fresh: [] }))}>
          {t('later')}
        </Button>
      </div>
    </section>
  );
}

const lockNote = (s: Site) => t('opensWith', { metres: s.needsRating.toLocaleString() });
/** Where the pins go, in per cent. Neighbours are moved apart so that each one can be pressed on a tablet. */
const PINS = (() => {
  const gap = 7.4;
  const pins = SITES.map((s) => {
    const x = ((s.position[0] + 180) / 360) * 100;
    const y = ((90 - s.position[1]) / 360) * 100;
    return { site: s, x, y, trueX: x, trueY: y };
  });
  for (let n = 0; n < 60; n++)
    for (const a of pins)
      for (const b of pins) {
        const dx = b.x - a.x;
        const dy = b.y - a.y;
        const d = Math.hypot(dx, dy);
        if (a === b || d >= gap) continue;
        const push = (gap - d) / 2 / Math.max(d, 0.01);
        a.x -= dx * push;
        a.y -= dy * push;
        b.x += dx * push;
        b.y += dy * push;
      }
  // The map is 360 wide and 168 tall, so heights are a share of a smaller number.
  return pins.map((p) => ({ ...p, y: (p.y * 360) / 168, trueY: (p.trueY * 360) / 168 }));
})();
/** The picture for each kind of place, so that the colour is never the only difference. */
const SPOTS = { new: 'down', seen: 'tick', shut: 'lock' };
const Spot = ({ state }: { state: keyof typeof SPOTS }) => (
  <span className={`spot ${state}`} aria-hidden="true">
    <Icon name={SPOTS[state]} size={16} />
  </span>
);
const foundAt = (p: Profile, s: Site) => creaturesAt(s.id).filter((c) => p.scanned.includes(c.id)).length;
const WAY_ICONS: Record<Way, string> = {
  scuba: 'mask',
  snorkel: 'swimmer',
  submarine: 'submarine',
  expedition: 'submarine',
};
export function WorldMap() {
  const p = useProfile()!;
  const [saved, setSaved] = useState<string[]>([]);
  /** The place whose card is being looked at, which stands out on the map as well. */
  const [lit, setLit] = useState<string | null>(null);
  const stateOf = (s: Site) => (!isOpen(p, s) ? 'shut' : p.visited.includes(s.id) ? 'seen' : 'new');
  useEffect(() => void savedSites().then(setSaved), []);
  return (
    <Panel title={t('worldMap')} wide>
      <div className="map">
        <svg viewBox="0 0 360 168" aria-hidden="true">
          <path d={mapData.path} />
          {PINS.map((p) => (
            <g key={p.site.id} className="pin-line">
              <line x1={p.trueX * 3.6} y1={p.trueY * 1.68} x2={p.x * 3.6} y2={p.y * 1.68} />
              <circle cx={p.trueX * 3.6} cy={p.trueY * 1.68} r="0.9" />
            </g>
          ))}
        </svg>
        {PINS.map(({ site: s, x, y }) => {
          const open = isOpen(p, s);
          const state = stateOf(s);
          return (
            <button
              key={s.id}
              type="button"
              className={`pin ${state} ${lit === s.id ? 'lit' : ''} ${y < 15 ? 'high' : ''} ${x < 18 ? 'west' : x > 82 ? 'east' : ''}`}
              style={{ left: `${x}%`, top: `${y}%` }}
              onClick={() => openPanel('plan', s.id)}
              aria-label={`${s.name}. ${s.place}. ${open ? t('open') : lockNote(s)}`}
            >
              <Icon name={SPOTS[state]} size={16} />
              <span className="pin-name" aria-hidden="true">
                {s.name}
              </span>
            </button>
          );
        })}
      </div>
      <ul className="legend">
        {(['new', 'seen', 'shut'] as const).map((state) => (
          <li key={state}>
            <Spot state={state} /> {t(key(`spot-${state}`))}
          </li>
        ))}
      </ul>
      <ul className="site-list">
        {SITES.map((s) => (
          <li key={s.id}>
            <button
              type="button"
              onClick={() => openPanel('plan', s.id)}
              onPointerEnter={(e) => e.pointerType === 'mouse' && setLit(s.id)}
              onPointerLeave={() => setLit(null)}
              onFocus={() => setLit(s.id)}
              onBlur={() => setLit(null)}
            >
              <Spot state={stateOf(s)} />
              <span className="words">
                <b>{s.name}</b>
                <span>{s.place}</span>
                <span className="ways-here">
                  {s.ways.map((w) => (
                    <span key={w}>
                      <Icon name={WAY_ICONS[w]} size={18} /> {t(key(`way-${w}`))}
                    </span>
                  ))}
                </span>
                <small>
                  {isOpen(p, s)
                    ? t('found', { n: foundAt(p, s), all: creaturesAt(s.id).length })
                    : lockNote(s)}
                  {saved.includes(s.id) && ` · ${t('readyOffline')}`}
                </small>
                {foundAt(p, s) > 0 && (
                  <progress max={creaturesAt(s.id).length} value={foundAt(p, s)} aria-hidden="true" />
                )}
              </span>
            </button>
          </li>
        ))}
      </ul>
      {has('F63') && (
        <p>
          <Button icon="compass" onClick={() => openPanel('activity', 'F63')}>
            {t('sailThere')}
          </Button>
        </p>
      )}
    </Panel>
  );
}

export function PlanDive({ siteId }: { siteId: string }) {
  const s = siteOf(siteId);
  const p = useProfile()!;
  const plan = useGame((g) => g.plan);
  const symbols = useGame((g) => g.settings.symbols);
  const [way, setWay] = useState<Way>(s.ways.includes(plan.way) ? plan.way : s.ways[0]);
  const topic = lesson.site === s.id && lesson.creature ? creature(lesson.creature) : null;
  // A teacher's topic starts at a time and in a season when that Creature can be met.
  const when = topic?.behaviour;
  const usual = s.season ?? 'summer';
  const [time, setTime] = useState<Time>(when?.when ?? 'day');
  const [weather, setWeather] = useState<Weather>('calm');
  const [season, setSeason] = useState<Season>(
    when?.seasons && !when.seasons.includes(usual) ? when.seasons[0] : usual,
  );
  const [tide, setTide] = useState<'low' | 'high'>(when?.tide ?? 'low');
  const [canGo, setCanGo] = useState(true);
  // A place chosen on the map only counts for this page.
  useEffect(
    () => () => {
      if (!session.dive) session.from = null;
    },
    [],
  );
  useEffect(() => void isReady(s.id).then(setCanGo), [s.id]);
  useEffect(() => void loadPack(s.id), [s.id]);
  const open = isOpen(p, s);
  // The Captain explains why nobody can go to a deep place in Scuba, even before it is open.
  useEffect(() => {
    if (s.whyNotScuba && !s.ways.includes('scuba')) captain(s.whyNotScuba);
  }, [s]);
  const go = () => {
    setPlan({ site: s.id, way, time, weather, season, tide, extra: null });
    startDive();
  };
  return (
    <Panel
      title={s.name}
      wide
      back={() => openPanel('map')}
      footer={
        open && (
          <>
            {!canGo && <p>{t('needsConnection')}</p>}
            <div className="row wrap">
              <Button kind="main" icon="down" className="btn main big-one" onClick={go} disabled={!canGo}>
                <Word id="dive">{t('dive')}</Word>
              </Button>
              {way === 'scuba' && has('F53') && (
                <Button icon="tick" onClick={() => openPanel('activity', 'F53')}>
                  {t('kitCheck')}
                </Button>
              )}
            </div>
          </>
        )
      }
    >
      <p className="lead">{s.place}</p>
      {topic && (
        <div className="note">
          <b>{t('lessonTopic', { name: topic.name })}</b> <Say text={topic.hint} />{' '}
          <ReadButton small text={topic.hint} />
        </div>
      )}
      {s.reconstruction && <p className="label">{t('reconstruction')}</p>}
      <p>
        <Say text={s.about} /> <ReadButton small text={s.about} />
      </p>
      {s.notes?.map((n, i) => (
        <p key={i}>
          <Say text={n.text} /> <ReadButton small text={n.text} /> <Source id={n.source} />
        </p>
      ))}
      {!s.ways.includes('scuba') && s.whyNotScuba && (
        <p className="note">
          <Say text={s.whyNotScuba} /> <ReadButton small text={s.whyNotScuba} />
        </p>
      )}
      {!open ? (
        <div className="note">
          <Icon name="lock" /> {lockNote(s)} {t('yourRating', { metres: depthRating(p).toLocaleString() })}
        </div>
      ) : (
        <>
          <fieldset className="ways">
            <legend>{t('howWillYouExplore')}</legend>
            {s.ways.map((w) => (
              <button
                key={w}
                type="button"
                aria-pressed={w === way}
                onClick={() => {
                  setWay(w);
                  if (w === 'scuba') captain(CAPTAIN.lines.chooseScuba, true);
                  if (w === 'submarine') captain(CAPTAIN.lines.chooseSubmarine, true);
                  if (w === 'snorkel') captain(CAPTAIN.lines.chooseSnorkel, true);
                }}
              >
                {!symbols && (
                  <span className="badge-icon" aria-hidden="true">
                    <Icon name={WAY_ICONS[w]} size={26} />
                  </span>
                )}
                <span>
                  <b>
                    <Word id={w}>{t(key(`way-${w}`))}</Word>
                  </b>
                  <span>{t(key(`way-${w}-note`))}</span>
                </span>
              </button>
            ))}
          </fieldset>
          {s.props.includes('tide') && (
            <>
              <Choice
                label={t('tide')}
                value={tide}
                set={setTide}
                options={(['low', 'high'] as const).map((v) => ({
                  value: v,
                  label: t(key(`tide-${v}`)),
                  sym: v,
                }))}
              />
              <p className="note">{t(key(`tide-${tide}-note`))}</p>
            </>
          )}
          {has('F13') && (
            <details>
              <summary>{t('conditions')}</summary>
              <Choice
                label={t('time')}
                value={time}
                set={setTime}
                options={(['day', 'night'] as const).map((v) => ({ value: v, label: t(v), sym: v }))}
              />
              <Choice
                label={t('weather')}
                value={weather}
                set={setWeather}
                options={(['calm', 'windy', 'storm'] as const).map((v) => ({
                  value: v,
                  label: t(key(`weather-${v}`)),
                  sym: v,
                }))}
              />
              <Choice
                label={t('season')}
                value={season}
                set={setSeason}
                options={(['spring', 'summer', 'autumn', 'winter'] as const).map((v) => ({
                  value: v,
                  label: t(v),
                  sym: v,
                }))}
              />
              <p className="note">{t('seasonLocal')}</p>
            </details>
          )}
          <Now site={s.id} time={time} season={season} tide={tide} />
          {season === 'winter' && s.props.includes('ice') && <p className="note">{t('winterIce')}</p>}
        </>
      )}
      {s.facts && (
        <>
          <h3>
            <Word id="facts">{t('factsHere')}</Word>
          </h3>
          <ul className="plain">
            {s.facts.map((f) => (
              <li key={f.id} className="entry">
                <p>
                  <Say text={f.text} /> <ReadButton small text={f.text} />
                </p>
                <Source id={f.source} />
              </li>
            ))}
          </ul>
        </>
      )}
      <h3>
        <Word id="mission">{t('missionsHere')}</Word>
      </h3>
      <MissionList list={MISSIONS.filter((m) => m.site === s.id)} />
    </Panel>
  );
}

/** Which animals are away, asleep or busy with something else at the chosen time, and why. */
function Now({ site, ...when }: { site: string } & Pick<DivePlan, 'time' | 'season' | 'tide'>) {
  const p = useProfile()!;
  const list = changes(creaturesAt(site), when);
  const goals = MISSIONS.find((m) => m.id === p.mission && m.site === site)?.goals ?? [];
  const missing = list.find(
    (x) =>
      x.state !== 'different' &&
      goals.some(
        (g, i) =>
          g.creature === x.creature.id &&
          (x.state === 'away' || g.kind === 'behaviour') &&
          (p.goals[p.mission!]?.[i] ?? 0) < g.count,
      ),
  );
  return (
    <div aria-live="polite">
      {missing && <p className="note">{t('missionAway', { name: missing.creature.name })}</p>}
      {list.length > 0 && (
        <>
          <h3>
            <Word id="different">{t('whoIsAbout')}</Word>
          </h3>
          <ul className="plain">
            {list.map(({ creature: c, state, why }) => (
              <li key={c.id} className="entry">
                <b>{p.scanned.includes(c.id) ? c.name : t('notYetFound')}</b>
                {state !== 'different' && <span className="tag">{t(state)}</span>}
                <p>
                  <Say text={why.text} /> <ReadButton small text={why.text} />
                </p>
                <Source id={why.source} />
              </li>
            ))}
          </ul>
        </>
      )}
    </div>
  );
}

function MissionList({ list }: { list: typeof MISSIONS }) {
  const p = useProfile()!;
  return (
    <ul className="missions">
      {list.map((m) => {
        const done = p.missionsDone.includes(m.id);
        const ready = missionOpen(p, m) && isOpen(p, siteOf(m.site));
        return (
          <li key={m.id} className={done ? 'done' : ''}>
            <div>
              <b>
                {done && <Icon name="tick" size={18} />} <Say text={m.title} />
              </b>
              <p>
                <Say text={m.brief} /> <ReadButton small text={m.brief} pack={m.site} />
              </p>
              {!ready && <small>{t(missionOpen(p, m) ? 'siteNotOpen' : 'missionLater')}</small>}
            </div>
            {ready &&
              (p.mission === m.id ? (
                <span className="tag">
                  <Word id="chosen">{t('chosen')}</Word>
                </span>
              ) : (
                <Button
                  onClick={() => {
                    updateProfile((q) => ({
                      mission: m.id,
                      goals: q.missionsDone.includes(m.id)
                        ? { ...q.goals, [m.id]: m.goals.map(() => 0) }
                        : q.goals,
                    }));
                    void loadPack(m.site);
                    captain(m.brief, true);
                    setPlan({ site: m.site });
                  }}
                  aria-label={`${t('choose')}: ${say(m.title)}`}
                >
                  <Word id="choose">{t('choose')}</Word>
                </Button>
              ))}
          </li>
        );
      })}
    </ul>
  );
}
export function Missions() {
  const p = useProfile()!;
  return (
    <Panel title={t('missions')} wide>
      <p>{t('missionsNote')}</p>
      {SITES.map((s) => {
        const list = MISSIONS.filter((m) => m.site === s.id);
        return (
          <details key={s.id} open={isOpen(p, s) && (s.id === 'reef' || p.visited.includes(s.id))}>
            <summary>
              {s.name} · {list.filter((m) => p.missionsDone.includes(m.id)).length}/{list.length}
            </summary>
            <MissionList list={list} />
          </details>
        );
      })}
    </Panel>
  );
}
