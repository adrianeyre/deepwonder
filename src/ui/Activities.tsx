import { useCallback, useEffect, useState, type ComponentType } from 'react';
import { ACTIVITIES, loadActivity, type ActivityProps } from '../activities';
import { loadPack } from '../audio/speech';
import { play } from '../audio/sound';
import { say, t } from '../content';
import { openPanel, recordActivity, useProfile } from '../game/store';
import { Icon } from './icons';
import { usePhone } from './phone';
import { Safe } from './Safe';
import { Button, Choice, Panel, ReadButton, Say, key } from './kit';

const GROUP_ICONS: Record<string, string> = {
  dives: 'mask',
  encounters: 'view',
  boat: 'home',
  body: 'fish',
  care: 'care',
  games: 'puzzle',
  grownups: 'person2',
  make: 'pencil',
  ocean: 'waves',
  print: 'print',
  stories: 'book',
};

export function Activities() {
  const p = useProfile();
  const phone = usePhone();
  const [q, setQ] = useState('');
  const [group, setGroup] = useState('all');
  const shown = ACTIVITIES.filter((a) => !a.hidden);
  const list = shown.filter(
    (a) =>
      (group === 'all' || a.group === group) &&
      `${say(a.title)} ${say(a.about)}`.toLowerCase().includes(q.trim().toLowerCase()),
  );
  return (
    <Panel title={t('activities')} wide>
      <label className="search">
        {t('findActivity')}
        <span className="search-box">
          <Icon name="search" />
          <input type="search" value={q} onChange={(e) => setQ(e.target.value)} />
        </span>
      </label>
      <div className="filters">
        <Choice
          label={t('kindOfActivity')}
          value={group}
          set={setGroup}
          options={[
            { value: 'all', label: t('everything') },
            ...[...new Set(shown.map((a) => a.group))].map((g) => ({
              value: g,
              label: t(key(`group-${g}`)),
            })),
          ]}
        />
      </div>
      <p className="visually-hidden" role="status">
        {(q || group !== 'all') && t('activitiesShown', { n: list.length })}
      </p>
      {!list.length && (
        <div className="empty">
          <Icon name="search" size={40} />
          <p>{t('noActivities')}</p>
          <Button
            onClick={() => {
              setQ('');
              setGroup('all');
            }}
          >
            {t('showEverything')}
          </Button>
        </div>
      )}
      {[...new Set(list.map((a) => a.group))].map((g) => (
        <section key={g}>
          <h3>{t(key(`group-${g}`))}</h3>
          {phone && (g === 'dives' || g === 'encounters') && <p>{t('biggerScreen')}</p>}
          <ul className="activities">
            {list
              .filter((a) => a.group === g)
              .map((a) => (
                <li key={a.id}>
                  <button
                    type="button"
                    className={p?.activities.includes(a.id) ? 'finished' : ''}
                    onClick={() => openPanel('activity', a.id)}
                  >
                    <span className="badge-icon" aria-hidden="true">
                      <Icon name={p?.activities.includes(a.id) ? 'tick' : (GROUP_ICONS[g] ?? 'flask')} />
                    </span>
                    <span className="words">
                      <b>
                        <Say text={a.title} />
                        {p?.activities.includes(a.id) && (
                          <span className="visually-hidden">, {t('done')}</span>
                        )}
                      </b>
                      <span>
                        <Say text={a.about} />
                      </span>
                    </span>
                  </button>
                </li>
              ))}
          </ul>
        </section>
      ))}
    </Panel>
  );
}

export function ActivityPage({ arg }: { arg: string }) {
  const [id, rest = null] = arg.split(':') as [string, string?];
  const info = ACTIVITIES.find((a) => a.id === id);
  const [part, setPart] = useState<{ Part: ComponentType<ActivityProps>; data: never } | 'failed' | null>(
    null,
  );
  const [round, setRound] = useState(0);
  // The same function every time, because some activities finish from an effect that would otherwise run for ever.
  const finish = useCallback(() => {
    recordActivity(id);
    play('reward');
  }, [id]);
  useEffect(() => {
    let live = true;
    void loadPack(`act-${id}`);
    loadActivity(id)
      .then((x) => live && setPart(x))
      .catch(() => live && setPart('failed'));
    return () => {
      live = false;
    };
  }, [id, round]);
  return (
    <Panel title={info ? say(info.title) : t('activities')} wide back={() => openPanel('activities')}>
      {info && (
        <p className="lead">
          <Say text={info.about} /> <ReadButton small text={info.about} />
        </p>
      )}
      {part === null && <p>{t('gettingReady')}</p>}
      {part === 'failed' && (
        <>
          <p role="alert">{t(navigator.onLine ? 'activityProblem' : 'needsConnection')}</p>
          <Button onClick={() => setRound((n) => n + 1)}>{t('tryAgain')}</Button>
        </>
      )}
      {part && part !== 'failed' && (
        <Safe instead={<p role="alert">{t('activityProblem')}</p>} key={`${id}-${round}`}>
          <part.Part data={part.data} arg={rest} finish={finish} />
        </Safe>
      )}
    </Panel>
  );
}
