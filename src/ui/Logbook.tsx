import { Suspense, lazy, useEffect, useMemo, useState } from 'react';
import {
  CAPTAIN,
  CREATURES,
  SITES,
  SOURCES,
  creature,
  creaturesAt,
  factsFor,
  has,
  reviewed,
  say,
  site as siteOf,
  t,
  uiText,
  type Creature,
  type Text,
  type UiKey,
} from '../content';
import { captain, loadPack } from '../audio/speech';
import soundsJson from '../../content/sounds.json';
import { play, playRecording } from '../audio/sound';
import { listPhotos } from '../game/photos';
import type { Photo } from '../game/save';
import { makeQuiz } from '../game/quiz';
import { openPanel, setSettings, updateProfile, useGame, useProfile } from '../game/store';
import { animalPack } from '../content/spoken';
import { WORDS, spokenWord } from '../content/words';
import { Icon } from './icons';
import { Safe } from './Safe';
import { Dropdown } from './Dropdown';
import { Button, Choice, Panel, ReadButton, Say, Word, key, thumb } from './kit';

const CreatureView = lazy(() => import('../world/CreatureView'));
export const Source = ({ id }: { id: string }) => {
  const s = SOURCES[id];
  return s ? (
    <a className="source" href={s.url} target="_blank" rel="noopener noreferrer">
      {t('source')}: {s.publisher}
    </a>
  ) : null;
};
export function LevelChoice() {
  const level = useGame((s) => s.settings.level);
  return (
    <Choice
      label={t('readingLevel')}
      value={level}
      set={(l) => setSettings({ level: l })}
      options={[
        { value: 'easy', label: t('levelEasy') },
        { value: 'full', label: t('levelFull') },
      ]}
    />
  );
}

/** A line of the Logbook's own words, which can be read aloud like the rest of the page. */
const Said = ({ id, className }: { id: UiKey; className?: string }) => (
  <p className={className}>
    {t(id)} <ReadButton small text={uiText(id)} about={uiText(id)} />
  </p>
);

/** Photos of the Player's own Avatar, newest first. */
function MePage({ owner }: { owner: string }) {
  const [list, setList] = useState<Photo[]>([]);
  useEffect(() => void listPhotos(owner).then((x) => setList(x.filter((q) => q.site === 'boat'))), [owner]);
  return (
    <>
      {!list.length && <Said id="noAvatarPhotos" />}
      <ul className="photos">
        {list.map((x) => (
          <li key={x.id}>
            <img src={x.image} alt={t('avatarPhoto')} />
            <span>{new Date(x.taken).toLocaleDateString()}</span>
          </li>
        ))}
      </ul>
      <Button icon="shirt" onClick={() => openPanel('locker')}>
        {t('openLocker')}
      </Button>
    </>
  );
}

/** Pages that belong to a later feature. */
const LATER: Record<string, string | undefined> = {
  pairs: 'F69',
  science: 'F145',
  wrecks: 'F9',
  words: 'F37',
  me: 'F43',
};
export function Logbook() {
  const p = useProfile()!;
  const [tab, setTab] = useState<
    'creatures' | 'pairs' | 'science' | 'wrecks' | 'words' | 'signals' | 'litter' | 'me'
  >('creatures');
  return (
    <Panel title={t('logbook')} wide>
      <div className="row wrap">
        <Choice
          label={t('pages')}
          value={tab}
          set={setTab}
          options={(['creatures', 'pairs', 'science', 'wrecks', 'words', 'signals', 'litter', 'me'] as const)
            .filter((v) => !(v in LATER) || has(LATER[v]!))
            .map((v) => ({
              value: v,
              label: t(key(`tab-${v}`)),
              sym: `tab-${v}`,
            }))}
        />
        <LevelChoice />
      </div>
      {tab === 'creatures' && (
        <>
          <div className="row">
            <Button icon="star" onClick={() => openPanel('quiz')}>
              {t('quiz')}
            </Button>
            <Button icon="person" onClick={() => openPanel('size')}>
              {t('compareSizes')}
            </Button>
          </div>
          {SITES.map((s) => {
            const list = creaturesAt(s.id);
            const n = list.filter((c) => p.scanned.includes(c.id)).length;
            return (
              <details key={s.id} open={n > 0 || s.id === 'reef'}>
                <summary>
                  {s.name} · {t('found', { n, all: list.length })}
                  <progress max={list.length} value={n} aria-hidden="true" />
                </summary>
                <ul className="cards">
                  {list.map((c) =>
                    p.scanned.includes(c.id) ? (
                      <li key={c.id}>
                        <button type="button" onClick={() => openPanel('creature', c.id)}>
                          <img src={thumb(c.id)} alt="" loading="lazy" width="160" height="120" />
                          <b>{c.name}</b>
                        </button>
                      </li>
                    ) : (
                      <li key={c.id} className="unknown">
                        <img src={thumb(c.id)} alt="" loading="lazy" width="160" height="120" />
                        <b>{t('notYetFound')}</b>
                        <small>
                          <Say text={c.hint} />
                        </small>
                        <ReadButton small text={c.hint} about={c.hint} pack={s.id} />
                      </li>
                    ),
                  )}
                </ul>
              </details>
            );
          })}
        </>
      )}
      {tab === 'pairs' && <PairsPage found={foundPairs(p.made.F69)} />}
      {tab === 'science' && <SciencePage tows={p.made.F145} />}
      {tab === 'wrecks' && <WrecksPage made={p.made.F9} />}
      {tab === 'me' && <MePage owner={p.id} />}
      {tab === 'words' && <WordsPage collected={p.words} />}
      {tab === 'signals' && (
        <ul className="plain">
          {CAPTAIN.signals.map((s) => (
            <li key={s.id} className="entry">
              <b>
                <Say text={s.name} /> {p.signals.includes(s.id) && <Icon name="tick" size={16} />}
              </b>
              <p>
                <Say text={s.meaning} /> <Say text={s.hands} />{' '}
                <ReadButton small text={[s.meaning, s.hands]} />
              </p>
              <Source id={s.source} />
            </li>
          ))}
        </ul>
      )}
      {tab === 'litter' && (
        <ul className="plain">
          {CAPTAIN.litter.map((l) => (
            <li key={l.id} className="entry">
              <b>
                <Say text={l.name} />
              </b>
              {p.litterKinds.includes(l.id) ? (
                <>
                  <p>
                    <Say text={l.text} /> <ReadButton small text={l.text} />
                  </p>
                  <Source id={l.source} />
                </>
              ) : (
                <Said id="litterHint" />
              )}
            </li>
          ))}
        </ul>
      )}
    </Panel>
  );
}
type Pairs = Pick<typeof import('../../content/activities/F69.json'), 'names' | 'pairs'>;
const foundPairs = (v: unknown) => (Array.isArray(v) ? v.filter((x) => typeof x === 'string') : []);
/** Partners found in the partnership activity (F69). */
function PairsPage({ found }: { found: string[] }) {
  const [data, setData] = useState<Pairs>();
  useEffect(() => {
    void import('../../content/activities/F69.json').then((m) => setData(m.default));
  }, []);
  if (!data) return null;
  const name = (id: string): Text => {
    const c = creature(id);
    return c ? { easy: c.name, full: c.name } : data.names[id as keyof Pairs['names']];
  };
  const mine = data.pairs.filter((p) => found.includes(p.id));
  return (
    <>
      <Said id={mine.length ? 'pairsNote' : 'noPairs'} />
      <ul className="plain">
        {mine.map((p) => (
          <li key={p.id} className="entry">
            <b>
              <Say text={name(p.a)} /> + <Say text={name(p.b)} />
            </b>
            <p>
              <Say text={p.why} /> <ReadButton small text={p.why} pack="act-F69" />
            </p>
            <Source id={p.source} />
          </li>
        ))}
      </ul>
      <Button icon="flask" onClick={() => openPanel('activity', 'F69')}>
        {t('findPairs')}
      </Button>
    </>
  );
}
type Tow = Partial<Record<'day' | 'night', Record<string, number>>>;
/** Plankton counts from the towing activity (F145), so that day and night can be compared. */
function SciencePage({ tows }: { tows: unknown }) {
  const [kinds, setKinds] = useState<{ id: string; name: Text }[]>();
  useEffect(() => {
    void import('../../content/activities/F145.json').then((m) => setKinds(m.default.kinds));
  }, []);
  const [mapped, setMapped] = useState<{ text: Text; source: string }[]>([]);
  useEffect(() => {
    void import('../../content/activities/F62.json').then((m) => setMapped(m.default.notes));
    void loadPack('act-F62');
  }, []);
  const log = (tows ?? {}) as Tow;
  if (!kinds) return null;
  return (
    <>
      <Said id={log.day || log.night ? 'towsNote' : 'noTows'} />
      {(log.day || log.night) && (
        <table className="tows">
          <caption>{t('tows')}</caption>
          <thead>
            <tr>
              <th scope="col">{t('towKind')}</th>
              <th scope="col">{t('towDay')}</th>
              <th scope="col">{t('towNight')}</th>
            </tr>
          </thead>
          <tbody>
            {kinds.map((k) => (
              <tr key={k.id}>
                <th scope="row">
                  <Say text={k.name} />
                </th>
                <td>{log.day ? (log.day[k.id] ?? 0) : '-'}</td>
                <td>{log.night ? (log.night[k.id] ?? 0) : '-'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <Button icon="flask" onClick={() => openPanel('activity', 'F145')}>
        {t('towAgain')}
      </Button>
      <h3>{t('unmapped')}</h3>
      {mapped.map((n) => (
        <p key={n.source}>
          <Say text={n.text} /> <ReadButton small text={n.text} /> <Source id={n.source} />
        </p>
      ))}
      <Button icon="map" onClick={() => openPanel('activity', 'F62')}>
        {t('mapSome')}
      </Button>
    </>
  );
}
type Wrecks = Pick<typeof import('../../content/activities/F9.json'), 'courses' | 'notes'>;
/** The invented wrecks (F9), and why real ones are left alone. The reason is there from the start. */
function WrecksPage({ made }: { made: unknown }) {
  const [data, setData] = useState<Wrecks>();
  useEffect(() => {
    void import('../../content/activities/F9.json').then((m) => setData(m.default));
  }, []);
  if (!data) return null;
  const done = (made as { done?: unknown } | undefined)?.done;
  const explored = data.courses.filter((c) => Array.isArray(done) && done.includes(c.id));
  return (
    <>
      <h3>{t('wrecksWhy')}</h3>
      {data.notes.map((n, i) => (
        <div key={i} className="entry">
          <p>
            <Say text={n.text} /> <ReadButton small text={n.text} pack="act-F9" />
          </p>
          {n.source && <Source id={n.source} />}
        </div>
      ))}
      <h3>{t('wrecksExplored')}</h3>
      {explored.length === 0 && <Said id="noWrecks" />}
      <ul className="plain">
        {explored.map((c) => (
          <li key={c.id} className="entry">
            <b>
              <Say text={c.name} />
            </b>{' '}
            <span className="label">
              <Say text={c.label} />
            </span>
            <p>
              <Say text={c.about} /> <ReadButton small text={c.about} pack="act-F9" />
            </p>
          </li>
        ))}
      </ul>
      <Button icon="down" onClick={() => openPanel('activity', 'F9')}>
        {t('exploreWrecks')}
      </Button>
    </>
  );
}
function WordsPage({ collected }: { collected: string[] }) {
  const mine = WORDS.filter((w) => collected.includes(w.id));
  return (
    <>
      {mine.length ? <p>{t('wordsFound', { n: mine.length, all: WORDS.length })}</p> : <Said id="noWords" />}
      <dl>
        {mine.map((w) => (
          <div key={w.id} className="entry">
            <dt>
              <b>{w.word}</b> <i>{w.say}</i>
            </dt>
            <dd>
              <Say text={w.meaning} /> <ReadButton small text={spokenWord(w)} pack="words" />
            </dd>
          </div>
        ))}
      </dl>
    </>
  );
}

const LINKED = has('F37') ? WORDS : [];
/** Highlights words from the glossary. Pressing one shows its meaning and adds it to the Logbook. */
export function Rich({ text }: { text: Text }) {
  const s = say(text);
  const [open, setOpen] = useState<string | null>(null);
  const parts = useMemo(() => {
    const used = new Set<string>();
    const found = LINKED.flatMap((w) => {
      const m = new RegExp(`\\b${w.word}s?\\b`, 'i').exec(s);
      return m ? [{ w, at: m.index, len: m[0].length }] : [];
    }).sort((a, b) => a.at - b.at || b.len - a.len);
    const out: (string | { w: (typeof WORDS)[number]; text: string })[] = [];
    let at = 0;
    for (const f of found) {
      if (f.at < at || used.has(f.w.id)) continue;
      used.add(f.w.id);
      out.push(s.slice(at, f.at), { w: f.w, text: s.slice(f.at, f.at + f.len) });
      at = f.at + f.len;
    }
    out.push(s.slice(at));
    return out;
  }, [s]);
  const w = WORDS.find((x) => x.id === open);
  return (
    <>
      {parts.map((x, i) =>
        typeof x === 'string' ? (
          x
        ) : (
          <button
            key={i}
            type="button"
            className="word"
            aria-expanded={open === x.w.id}
            onClick={() => {
              setOpen(open === x.w.id ? null : x.w.id);
              updateProfile((p) => (p.words.includes(x.w.id) ? {} : { words: [...p.words, x.w.id] }));
            }}
          >
            {x.text}
          </button>
        ),
      )}
      <span aria-live="polite">
        {w && (
          <span className="meaning" role="note">
            <b>{w.word}</b> <i>({w.say})</i> <Say text={w.meaning} />{' '}
            <ReadButton small text={spokenWord(w)} pack="words" />
          </span>
        )}
      </span>
    </>
  );
}

export function CreaturePage({ id }: { id: string }) {
  const c = creature(id);
  const p = useProfile()!;
  const seen = new Set(p.seen);
  const facts = factsFor(c, seen);
  const more = c.facts.length - facts.length;
  useEffect(() => void loadPack(animalPack(c.id)), [c.id]);
  const past = siteOf(c.site).reconstruction;
  const when = [
    ...(c.night ? [['nowNight', c.night.text, c.night.source] as const] : []),
    ...(c.season ? [['nowSeason', c.season.text, c.season.source] as const] : []),
  ];
  // A Fact that is an interpretation says so first, aloud as well as in print.
  const told = (f: (typeof facts)[number]) =>
    f.interpretation ? [uiText(past ? 'fossilIdea' : 'interpretation'), f.text] : [f.text];
  const all = [
    c.look,
    ...facts.flatMap(told),
    c.size.text,
    c.diet.text,
    c.range.text,
    ...when.map((w) => w[1]),
    c.status.text,
  ];
  return (
    <Panel title={c.name} wide back={() => openPanel('logbook')}>
      <div className="creature">
        <div className="creature-view">
          <Suspense fallback={<img src={thumb(id)} alt="" />}>
            <Safe instead={<img src={thumb(id)} alt="" width="320" height="240" />}>
              <CreatureView id={id} />
            </Safe>
          </Suspense>
          <p>
            <Say text={c.look} />
          </p>
        </div>
        <div>
          <p className="lead">
            <i>{c.species}</i> · {siteOf(c.site).name}
          </p>
          {past && <Said id="reconstruction" className="label" />}
          <div className="row wrap">
            <ReadButton text={[{ easy: c.name, full: c.name }, ...all]} />
            <LevelChoice />
          </div>
          <h3>
            <Word id="facts">{t('facts')}</Word>
          </h3>
          <ul className="plain">
            {facts.map((f) => (
              <li key={f.id} className="entry">
                {f.interpretation && (
                  <span className="label">{t(past ? 'fossilIdea' : 'interpretation')}</span>
                )}
                <p>
                  <Rich text={f.text} /> <ReadButton small text={told(f)} about={f.text} />
                </p>
                <Source id={f.source} />
              </li>
            ))}
          </ul>
          {more > 0 && <p className="note">{t('moreFacts', { n: more })}</p>}
          {!reviewed(c.id) && <Said id="factsReview" className="note" />}
          <dl>
            {(
              [
                ['size', c.size.text, c.size.source],
                ['diet', c.diet.text, c.diet.source],
                ['range', c.range.text, c.range.source],
                ...when,
                [`status-${c.status.code}`, c.status.text, c.status.source],
              ] as const
            ).map(([k, text, source]) => (
              <div key={k} className="entry">
                <dt>
                  <b>
                    <Word id={k.startsWith('status') ? 'status' : k}>{t(key(k))}</Word>
                  </b>
                </dt>
                <dd>
                  <Rich text={text} /> <ReadButton small text={text} about={text} />
                  <br />
                  <Source id={source} />
                </dd>
              </div>
            ))}
          </dl>
          <div className="row wrap">
            <Button icon="person" onClick={() => openPanel('size', id)}>
              {t('compareSizes')}
            </Button>
            {has('F86') && XRAY.has(id) && (
              <Button onClick={() => openPanel('activity', `F86:${id}`)}>{t('xray')}</Button>
            )}
            {SOUNDS.filter((s) => s.creature === id).map((s) => (
              <Button key={s.file} icon="speak" onClick={() => void playRecording(s.file)}>
                {t('hearIt')}: <Say text={s.what} />
              </Button>
            ))}
            {has('F46') && (
              <Button icon="print" onClick={() => openPanel('activity', `F46:${id}`)}>
                {t('colouring')}
              </Button>
            )}
          </div>
        </div>
      </div>
    </Panel>
  );
}

/** Creatures that the X-ray activity can show. */
const XRAY = new Set(
  'bottlenose-dolphin orca humpback-whale sperm-whale narwhal california-sea-lion emperor-penguin green-turtle blacktip-reef-shark clownfish seahorse octopus'.split(
    ' ',
  ),
);
const SOUNDS = soundsJson as { file: string; creature: string | null; what: Text }[];

/** True sizes beside something familiar. Very small Creatures are compared with a hand or a coin. */
const RULERS = [
  { id: 'bus', metres: 11, high: 4.4 },
  { id: 'diver', metres: 1.75, high: 1.75 },
  { id: 'hand', metres: 0.18, high: 0.18 },
  { id: 'coin', metres: 0.0245, high: 0.0245 },
  { id: 'woodlouse', metres: 0.015, high: 0.0075 },
] as const;
export function SizePage({ id }: { id: string | null }) {
  const p = useProfile()!;
  const list = CREATURES.filter((c) => p.scanned.includes(c.id));
  const [pick, setPick] = useState(id ?? list[0]?.id ?? null);
  const c = pick ? creature(pick) : null;
  const m = c?.size.metres ?? 1;
  // The giant isopod is a relation of the woodlouse, so that is the comparison to start with.
  const natural =
    c?.id === 'giant-isopod' ? 'woodlouse' : m > 7 ? 'bus' : m > 0.35 ? 'diver' : m > 0.03 ? 'hand' : 'coin';
  const [chosen, setChosen] = useState<string | null>(null);
  const ruler = RULERS.find((r) => r.id === (chosen ?? natural))!;
  if (!c)
    return (
      <Panel title={t('compareSizes')} back={() => openPanel('logbook')}>
        <Said id="scanFirst" />
      </Panel>
    );
  const w = Math.max(m, 0) + ruler.metres * (ruler.id === 'diver' ? 0.4 : 1) * 1.15;
  const scale = Math.min(92 / w, 46 / Math.max(ruler.high, c.size.measure === 'tall' ? m : m * 0.5));
  const times = m / ruler.metres;
  return (
    <Panel title={t('compareSizes')} wide back={() => openPanel('logbook')}>
      <Dropdown
        label={t('creature')}
        value={c.id}
        set={(v) => {
          setPick(v);
          setChosen(null);
        }}
        options={list.map((x) => ({ value: x.id, label: x.name }))}
      />
      <Choice
        label={t('besideWhat')}
        value={ruler.id}
        set={(v) => setChosen(v)}
        options={RULERS.map((r) => ({ value: r.id, label: t(key(`ruler-${r.id}`)) }))}
      />
      <div className="scale" role="img" aria-label={`${c.name}. ${say(c.size.text)}`}>
        <Ruler id={ruler.id} height={Math.max(0.6, ruler.high * scale)} />
        <img
          src={thumb(c.id)}
          alt=""
          style={
            c.size.measure === 'tall'
              ? { height: `${Math.max(0.6, m * scale)}cqw` }
              : { width: `${Math.max(0.6, m * scale)}cqw` }
          }
        />
      </div>
      <p className="lead">
        <Say text={c.size.text} /> <ReadButton small text={c.size.text} pack={animalPack(c.id)} />
      </p>
      <p>
        {times >= 1
          ? t('timesBigger', {
              name: c.name,
              n: times < 10 ? times.toFixed(1) : Math.round(times),
              what: t(key(`ruler-${ruler.id}-the`)),
            })
          : t('timesSmaller', {
              name: c.name,
              n: 1 / times < 10 ? (1 / times).toFixed(1) : Math.round(1 / times),
              what: t(key(`ruler-${ruler.id}-the`)),
            })}
      </p>
      <Source id={c.size.source} />
      <LevelChoice />
    </Panel>
  );
}
function Ruler({ id, height }: { id: string; height: number }) {
  const art: Record<string, [string, string]> = {
    diver: [
      '0 0 40 100',
      'M20 2a8 8 0 100 16 8 8 0 000-16zM11 20h18l6 32h-6l-3-16v28l4 34h-9l-1-30-1 30h-9l4-34V36l-3 16H5z',
    ],
    bus: [
      '0 0 250 100',
      'M8 4h234q6 0 6 8v68h-22a16 16 0 01-32 0H66a16 16 0 01-32 0H2V12q0-8 6-8zM12 14v18h226V14zM12 44v18h196V44zM214 44v34h22V44z',
    ],
    hand: [
      '0 0 70 100',
      'M20 98c-2-14-10-22-14-34-2-7 5-9 9-3l6 9V18c0-8 9-8 9 0V8c0-8 9-8 9 0v9c0-7 9-7 9 1v12c0-6 8-6 8 1v34c0 14-6 20-8 33z',
    ],
    woodlouse: [
      '0 0 200 100',
      'M22 74C18 34 52 10 100 10s84 24 80 64zM52 28q-9 20-8 42h4q-1-22 8-44zM78 18q-8 24-7 52h4q-1-28 7-53zM104 15q-3 26-2 55h4q-1-29 2-55zM130 18q3 24 4 52h4q-1-28-4-51zM154 29q5 20 6 41h4q-1-22-6-38zM36 78h6l-6 16h-6zM60 78h6l-4 16h-6zM84 78h6l-2 16h-6zM108 78h6l2 16h-6zM132 78h6l4 16h-6zM156 78h6l6 16h-6zM24 62L4 48l3-4 20 12z',
    ],
    coin: ['0 0 100 100', 'M50 2a48 48 0 100 96 48 48 0 000-96zm0 10a38 38 0 110 76 38 38 0 010-76z'],
  };
  const [box, d] = art[id];
  return (
    <svg viewBox={box} style={{ height: `${height}cqw` }} className="ruler">
      <path d={d} fillRule="evenodd" />
    </svg>
  );
}

export function QuizPage() {
  const p = useProfile()!;
  const last = useGame((s) => s.lastDive);
  const [quiz] = useState(() => makeQuiz(CREATURES, p.scanned, Date.now(), last?.scanned));
  const [at, setAt] = useState(0);
  const [wrong, setWrong] = useState<number[]>([]);
  const [right, setRight] = useState(false);
  const about = quiz[at] && animalPack(quiz[at].creature);
  useEffect(() => {
    if (about) void loadPack(about);
  }, [about]);
  if (!quiz.length)
    return (
      <Panel title={t('quiz')}>
        <Said id="quizNeeds" />
      </Panel>
    );
  if (at >= quiz.length)
    return (
      <Panel title={t('quizDone')}>
        <p className="lead">
          <Say text={CAPTAIN.lines.quizDone} />
        </p>
        <Button kind="main" onClick={() => openPanel(null)}>
          <Word id="done">{t('done')}</Word>
        </Button>
      </Panel>
    );
  const { question: q, creature: cid } = quiz[at];
  const answer = (i: number) => {
    if (right) return;
    if (i === q.answer) {
      setRight(true);
      play('right');
      captain(q.why, true);
    } else {
      setWrong((w) => [...w, i]);
      play('hint');
      captain(q.hint, true);
    }
  };
  const next = () => {
    if (at + 1 === quiz.length) {
      updateProfile((x) => ({ quizzes: x.quizzes + 1, points: x.points + 1 }));
      play('reward');
      captain(CAPTAIN.lines.quizDone, true);
    }
    setAt(at + 1);
    setWrong([]);
    setRight(false);
  };
  return (
    <Panel title={t('quizTitle', { n: at + 1, all: quiz.length })}>
      <div className="quiz">
        <progress max={quiz.length} value={at + (right ? 1 : 0)} aria-hidden="true" />
        <img src={thumb(cid)} alt={creature(cid).name} width="240" height="180" />
        <p className="lead">
          <Word id="question">
            <Say text={q.ask} />
          </Word>{' '}
          <ReadButton small text={[q.ask, ...q.options]} />
        </p>
        <ul className="options">
          {q.options.map((o, i) => (
            <li key={i}>
              <button
                type="button"
                className={right && i === q.answer ? 'right' : ''}
                disabled={wrong.includes(i) || (right && i !== q.answer)}
                onClick={() => answer(i)}
              >
                <Say text={o} />
                {right && i === q.answer && <Icon name="tick" />}
              </button>
            </li>
          ))}
        </ul>
        <div aria-live="polite">
          {right ? (
            <p className="note good">
              <Word id="right">{t('thatsRight')}</Word> <Say text={q.why} />
            </p>
          ) : wrong.length ? (
            <p className="note">
              <Word id="hint">{t('goodTry')}</Word> <Say text={q.hint} />
            </p>
          ) : null}
        </div>
        <div className="row">
          {right ? (
            <Button kind="main" onClick={next}>
              <Word id="next">{t('next')}</Word>
            </Button>
          ) : (
            <Button
              kind="quiet"
              onClick={() => {
                captain(CAPTAIN.lines.quizSkip, true);
                openPanel(null);
              }}
            >
              <Word id="skip">{t('skipQuiz')}</Word>
            </Button>
          )}
        </div>
        <LevelChoice />
      </div>
    </Panel>
  );
}

export function AfterDive() {
  const last = useGame((s) => s.lastDive);
  const list = (last?.scanned ?? []).map(creature).filter(Boolean) as Creature[];
  if (!last) return null;
  return (
    <Panel title={t('welcomeBackAboard')}>
      <p className="lead">
        {t('diveSummary', {
          site: siteOf(last.site).name,
          minutes: Math.max(1, Math.round(last.seconds / 60)),
          metres: Math.round(last.deepest).toLocaleString(),
        })}
      </p>
      {list.length ? (
        <ul className="cards">
          {list.map((c) => (
            <li key={c.id}>
              <button type="button" onClick={() => openPanel('creature', c.id)}>
                <img src={thumb(c.id)} alt="" width="160" height="120" />
                <b>{c.name}</b>
              </button>
            </li>
          ))}
        </ul>
      ) : (
        <Said id="nothingScanned" />
      )}
      <div className="row wrap">
        <Button kind="main" icon="star" onClick={() => openPanel('quiz')}>
          {t('takeQuiz')}
        </Button>
        <Button icon="book" onClick={() => openPanel('logbook')}>
          {t('logbook')}
        </Button>
        {has('F148') && (
          <Button icon="map" onClick={() => openPanel('activity', 'F148')}>
            {t('watchRoute')}
          </Button>
        )}
        <Button kind="quiet" onClick={() => openPanel(null)}>
          <Word id="skip">{t('skip')}</Word>
        </Button>
      </div>
    </Panel>
  );
}
