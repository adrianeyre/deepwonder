import { Suspense, lazy, useEffect, useRef, useState } from 'react';
import { t } from '../content';
import { BADGES, RANKS, UPGRADES, discoveries, rankOf, totalPoints, upgradesOf } from '../game/progress';
import { useGame, useProfile } from '../game/store';
import { AwardPicture } from './AwardPicture';
import type { AwardId } from './award-files';
import { Icon } from './icons';
import { Button, Panel, Word, key } from './kit';

const AwardView = lazy(() => import('../world/AwardView'));

interface Award {
  id: AwardId;
  have: boolean;
  /** What the Player did, or still has to do. */
  how: string;
}

export function Awards() {
  const p = useProfile()!;
  const [chosen, setChosen] = useState<AwardId | null>(null);
  const last = useRef<AwardId | null>(null);
  const fitted = new Set(upgradesOf(p));
  const rank = rankOf(p);
  const upgrades = UPGRADES.map((u): Award => ({
    id: `upgrade-${u.id}`,
    have: fitted.has(u.id),
    how: t('atPoints', { n: u.points }),
  }));
  const badges = BADGES.map((b) => ({
    id: `badge-${b.id}` as AwardId,
    have: p.badges.includes(b.id),
    how: t(key(`badge-${b.id}-how`)),
    kind: b.kind,
  }));
  // Coming back from one of them returns to its place in the list. The page itself first goes to the top.
  useEffect(() => {
    if (chosen) last.current = chosen;
    else if (last.current) document.getElementById(last.current)?.focus();
  }, [chosen]);

  const one = [...upgrades, ...badges].find((a) => a.id === chosen);
  if (one)
    return (
      <Panel title={t(key(one.id))} wide back={() => setChosen(null)}>
        <OneAward key={one.id} award={one} />
      </Panel>
    );
  const list = (awards: Award[]) => (
    <ul className="badges">
      {awards.map((a) => (
        <li key={a.id}>
          <button
            type="button"
            id={a.id}
            className={a.have ? 'have' : ''}
            aria-describedby={`${a.id}-how`}
            onClick={() => setChosen(a.id)}
          >
            <AwardPicture id={a.id} have={a.have} size={160} />
            <b>{t(key(a.id))}</b>
            <State award={a} />
          </button>
          <small id={`${a.id}-how`}>{a.how}</small>
        </li>
      ))}
    </ul>
  );
  return (
    <Panel title={t('awards')} wide>
      <h3>
        <Word id="rank">{t('rank')}</Word>
      </h3>
      <div className="rank-card">
        <Icon name="flag" size={44} />
        <div>
          <p className="rank-name">{t(key(`rank-${rank}`))}</p>
          <p>
            {rank + 1 < RANKS.length
              ? t('nextRank', { n: RANKS[rank + 1] - discoveries(p), rank: t(key(`rank-${rank + 1}`)) })
              : t('topRank')}
          </p>
          {rank + 1 < RANKS.length && (
            <progress
              max={RANKS[rank + 1] - RANKS[rank]}
              value={discoveries(p) - RANKS[rank]}
              aria-hidden="true"
            />
          )}
        </div>
      </div>
      <h3>
        <Word id="upgrades">{t('upgrades')}</Word>
      </h3>
      <p>{t('upgradesNote', { n: totalPoints(p) })}</p>
      {list(upgrades)}
      {(['discovery', 'learning', 'conservation'] as const).map((k) => (
        <section key={k}>
          <h3>
            <Word id="badges">{t(key(`badges-${k}`))}</Word>
          </h3>
          {list(badges.filter((b) => b.kind === k))}
        </section>
      ))}
    </Panel>
  );
}

/** Words and a symbol as well as the grey, so that nobody has to tell colours apart. */
function State({ award: { id, have } }: { award: Award }) {
  return (
    <span className="state">
      <Icon name={have ? 'tick' : 'lock'} size={18} />
      {t(have ? (id.startsWith('upgrade') ? 'fitted' : 'earned') : 'notEarned')}
    </span>
  );
}

function OneAward({ award }: { award: Award }) {
  const low = useGame((s) => s.settings.quality === 'low');
  const [turn, setTurn] = useState(0);
  const [ready, setReady] = useState(false);
  const { id, have, how } = award;
  return (
    <div className="one-award">
      <div className={have ? 'stand' : 'stand dull'}>
        {!ready && <AwardPicture id={id} size={512} />}
        <Suspense fallback={null}>
          <AwardView
            id={id}
            label={t('modelOf', { name: t(key(id)) })}
            turn={turn}
            setTurn={setTurn}
            low={low}
            onReady={() => setReady(true)}
          />
        </Suspense>
      </div>
      <div className="about">
        <State award={award} />
        <p className="lead">{how}</p>
        <div className="row wrap">
          <Button icon="left" onClick={() => setTurn((x) => x - 0.5)}>
            {t('turnLeft')}
          </Button>
          <Button icon="right" onClick={() => setTurn((x) => x + 0.5)}>
            {t('turnRight')}
          </Button>
        </div>
      </div>
    </div>
  );
}
