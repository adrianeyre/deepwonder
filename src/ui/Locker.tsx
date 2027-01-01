import { Suspense, lazy, useEffect, useRef, useState } from 'react';
import { loadPack } from '../audio/speech';
import { play } from '../audio/sound';
import { t, type Text } from '../content';
import {
  EARNED,
  FREE,
  PALETTE,
  PATTERNS,
  READY,
  colourOf,
  isUnlocked,
  needOf,
  towards,
  type AvatarLook,
  type EarnedKind,
  type Gear,
  type Need,
  type Worn,
} from '../game/avatar';
import { addPhoto } from '../game/photos';
import { rankOf } from '../game/progress';
import { notify, updateProfile, useProfile } from '../game/store';
import { Icon } from './icons';
import { Button, Choice, Panel, ReadButton, Toggle, key } from './kit';
import type { Pose, Shoot, Wear } from '../world/avatar/Preview';

const Preview = lazy(() => import('../world/avatar/Preview'));

const TABS = ['ready', 'me', 'head', 'aids', 'dive', 'boat', 'sub'] as const;
type Tab = (typeof TABS)[number];
type WornKind = {
  [K in keyof AvatarLook]: AvatarLook[K] extends Worn ? K : never;
}[keyof AvatarLook];
/** Cloth and fins have patterns. Glass, tanks and torches have colours only. */
const PATTERNED: readonly WornKind[] = ['cover', 'suit', 'gloves', 'fins', 'hat', 'jacket'];

const itemName = (kind: string, id: string) => t(key(`av-${kind}-${id}`));
const kindName = (kind: string) => t(key(`av-${kind}`));
/** Interface words as content, so that they can be read aloud. */
const spoken = (s: string): Text => ({ easy: s, full: s });
/** The name of something earned, such as "suit-dry". */
export const earnedName = (k: string) => t(key(`av-${k}`));

function howTo(need: Need, have: number, of: number) {
  if (need.by === 'badge') return t('earn-badge', { badge: t(key(`badge-${need.badge}`)) });
  if (need.by === 'rank') return t('earn-rank', { rank: t(key(`rank-${need.n}`)) });
  if (need.n === 1 && need.by === 'missions') return t('earn-mission');
  return `${t(key(`earn-${need.by}`), { n: need.n })} ${t('soFar', { n: have, all: of })}`;
}

interface Option {
  id: string;
  name: string;
  colour?: string;
  /** Why it is still locked, and how far the Player has got. */
  locked?: { how: string; have: number; of: number };
}
/** One set of choices. A locked one has a padlock and words, so it is never told apart by colour alone. */
function Options({
  label,
  value,
  options,
  set,
}: {
  label: string;
  value: string;
  options: Option[];
  set: (id: string) => void;
}) {
  return (
    <fieldset className="choice looks">
      <legend>
        {label} <ReadButton small pack="locker" text={[label, ...options.map((o) => o.name)].map(spoken)} />
      </legend>
      <div>
        {options.map((o) => (
          <button
            key={o.id}
            type="button"
            aria-pressed={o.id === value}
            aria-disabled={!!o.locked}
            className={o.locked ? 'locked' : ''}
            onClick={() => {
              if (o.locked) return;
              play('tap');
              set(o.id);
            }}
          >
            {o.colour && <i className="swatch" style={{ background: o.colour }} />}
            {o.locked && <Icon name="lock" size={18} />}
            <span>
              {o.name}
              {o.locked && (
                <>
                  <small>{o.locked.how}</small>
                  {o.locked.of > 1 && <progress max={o.locked.of} value={o.locked.have} aria-hidden="true" />}
                </>
              )}
            </span>
          </button>
        ))}
      </div>
    </fieldset>
  );
}

const colourOptions = (from: Record<string, string>) =>
  Object.keys(from).map((id) => ({ id, name: t(key(`colour-${id}`)), colour: colourOf(id) }));

export function Locker() {
  const p = useProfile()!;
  const newcomer = p.fresh.includes('avatar');
  const [tab, setTab] = useState<Tab>(newcomer ? 'ready' : 'me');
  const [past, setPast] = useState<Gear[]>([]);
  const [pose, setPose] = useState<Pose>('stand');
  const [turn, setTurn] = useState(0.35);
  const [saved, setSaved] = useState(false);
  const shoot = useRef<Shoot | null>(null);
  // Opening the Locker is how a Player sees what is new.
  useEffect(() => {
    void loadPack('locker');
    updateProfile((q) => (q.fresh.length ? { fresh: [] } : {}));
  }, []);

  const change = (f: (g: Gear) => Gear) => {
    setPast((x) => [...x.slice(-49), p.gear]);
    setSaved(false);
    updateProfile((q) => ({ gear: f(q.gear) }));
  };
  const undo = () => {
    const last = past.at(-1);
    if (!last) return;
    setPast(past.slice(0, -1));
    updateProfile(() => ({ gear: last }));
  };
  const dress = (o: Partial<AvatarLook>) => change((g) => ({ ...g, look: { ...g.look, ...o } }));
  const look = p.gear.look;
  const wear: Wear = tab === 'dive' ? 'dive' : 'boat';

  const free = (kind: keyof typeof FREE) => (
    <Options
      key={kind}
      label={kindName(kind)}
      value={look[kind] as string}
      options={FREE[kind].map((id) => ({
        id,
        name: kind === 'skin' ? t(key(`colour-${id}`)) : itemName(kind, id),
        colour: kind === 'skin' || kind === 'hairColour' ? colourOf(id) : undefined,
      }))}
      set={(id) => dress({ [kind]: id })}
    />
  );
  const earned = (kind: EarnedKind, value: string, set: (id: string) => void) => (
    <Options
      label={kindName(kind)}
      value={value}
      options={EARNED[kind].map(({ id }) => {
        const need = needOf(kind, id);
        if (!need || isUnlocked(p, kind, id)) return { id, name: itemName(kind, id) };
        const { have, of } = towards(p, need, rankOf(p));
        return { id, name: itemName(kind, id), locked: { how: howTo(need, have, of), have, of } };
      })}
      set={set}
    />
  );
  const worn = (kind: WornKind) => {
    const now = look[kind];
    const put = (o: Partial<Worn>) => dress({ [kind]: { ...now, ...o } });
    return (
      <div key={kind} className="worn">
        {kind === 'cover' || kind === 'glasses' ? (
          <Options
            label={kindName(kind)}
            value={now.id}
            options={FREE[kind].map((id) => ({ id, name: itemName(kind, id) }))}
            set={(id) => put({ id })}
          />
        ) : (
          earned(kind, now.id, (id) => put({ id }))
        )}
        {now.id !== 'none' && (
          <details>
            <summary>{t('coloursOf', { item: itemName(kind, now.id) })}</summary>
            <Options
              label={t('mainColour')}
              value={now.main}
              options={colourOptions(PALETTE)}
              set={(main) => put({ main: main as Worn['main'] })}
            />
            <Options
              label={t('secondColour')}
              value={now.accent}
              options={colourOptions(PALETTE)}
              set={(accent) => put({ accent: accent as Worn['accent'] })}
            />
            {PATTERNED.includes(kind) && (
              <Options
                label={t('pattern')}
                value={now.pattern}
                options={PATTERNS.map((id) => ({ id, name: t(key(`pattern-${id}`)) }))}
                set={(pattern) => put({ pattern: pattern as Worn['pattern'] })}
              />
            )}
          </details>
        )}
      </div>
    );
  };

  const photograph = () => {
    const image = shoot.current?.();
    if (!image) return;
    void addPhoto(p.id, {
      id: crypto.randomUUID(),
      creature: null,
      site: 'boat',
      depth: 0,
      taken: Date.now(),
      image,
    })
      .then(() => {
        play('photo');
        setSaved(true);
      })
      .catch(() => notify('info', 'photoFailed'));
  };

  return (
    <Panel title={t('locker')} wide>
      <div className="locker">
        <div className="mirror">
          <div className="views">
            <Suspense fallback={<div className="model" />}>
              <Preview
                gear={p.gear}
                show={tab === 'sub' ? 'sub' : 'avatar'}
                wear={wear}
                pose={pose}
                turn={turn}
                setTurn={setTurn}
                shoot={shoot}
              />
            </Suspense>
          </div>
          <div className="row wrap">
            <Button icon="left" onClick={() => setTurn((x) => x - 0.5)}>
              {t('turnLeft')}
            </Button>
            <Button icon="right" onClick={() => setTurn((x) => x + 0.5)}>
              {t('turnRight')}
            </Button>
          </div>
          {tab !== 'sub' && (
            <Choice
              label={t('pose')}
              read="locker"
              value={pose}
              set={setPose}
              options={(['stand', 'wave', 'sit'] as const).map((v) => ({
                value: v,
                label: t(key(`pose-${v}`)),
              }))}
            />
          )}
          <div className="row wrap">
            <Button icon="again" disabled={!past.length} onClick={undo}>
              {t('undo')}
            </Button>
            {tab !== 'sub' && (
              <Button icon="camera" onClick={photograph}>
                {t('photographMe')}
              </Button>
            )}
          </div>
          <p role="status">{saved && tab !== 'sub' && t('photographSaved')}</p>
        </div>
        <div className="wardrobe">
          <p>{t('lockerNote')}</p>
          <Choice
            label={t('lockerParts')}
            read="locker"
            value={tab}
            set={setTab}
            options={TABS.map((v) => ({ value: v, label: t(key(`locker-${v}`)) }))}
          />
          {tab === 'ready' && (
            <>
              <p>{t('readyNote')}</p>
              <Options
                label={t('locker-ready')}
                value={READY.find((r) => JSON.stringify(r.look) === JSON.stringify(look))?.id ?? ''}
                options={READY.map(({ id }) => ({ id, name: t(key(`ready-${id}`)) }))}
                set={(id) => change((g) => ({ ...g, look: READY.find((r) => r.id === id)!.look }))}
              />
            </>
          )}
          {tab === 'me' && (['body', 'face', 'skin', 'hair', 'hairColour'] as const).map(free)}
          {tab === 'head' && (['cover', 'glasses'] as const).map(worn)}
          {tab === 'aids' && (
            <>
              <p>{t('aidsNote')}</p>
              {free('hearing')}
              <div className="row">
                <Toggle label={t('av-cochlear')} on={look.cochlear} set={(cochlear) => dress({ cochlear })} />
                <ReadButton small pack="locker" text={spoken(t('av-cochlear'))} />
              </div>
              {(['arm', 'leg', 'chair'] as const).map(free)}
              <Options
                label={t('av-aidColour')}
                value={look.aidColour}
                options={colourOptions(PALETTE)}
                set={(c) => dress({ aidColour: c as AvatarLook['aidColour'] })}
              />
            </>
          )}
          {tab === 'dive' && (
            <>
              <p>{t('gearNote')}</p>
              {(['suit', 'mask', 'gloves', 'fins', 'tank', 'torch'] as const).map(worn)}
            </>
          )}
          {tab === 'boat' && (
            <>
              {(['hat', 'jacket'] as const).map(worn)}
              <Options
                label={t('av-patch')}
                value={look.patch ?? 'none'}
                options={[
                  { id: 'none', name: t('noPatch') },
                  ...p.badges.map((id) => ({ id, name: t(key(`badge-${id}`)) })),
                ]}
                set={(id) => dress({ patch: id === 'none' ? null : id })}
              />
              {!p.badges.length && <p>{t('patchLater')}</p>}
            </>
          )}
          {tab === 'sub' && (
            <>
              <p>{t('paintNote')}</p>
              {earned('paint', p.gear.paint, (paint) =>
                change((g) => ({ ...g, paint: paint as Gear['paint'] })),
              )}
              {earned('interior', p.gear.interior, (interior) =>
                change((g) => ({ ...g, interior: interior as Gear['interior'] })),
              )}
            </>
          )}
        </div>
      </div>
    </Panel>
  );
}
