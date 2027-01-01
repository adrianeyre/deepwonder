import { useEffect } from 'react';
import { hush, repeat, togglePause, useSpeech } from '../audio/speech';
import { play } from '../audio/sound';
import { creature, mission, say, t, type UiKey } from '../content';
import { dismiss, prefersLessMotion, useGame, type Notice } from '../game/store';
import { AwardPicture } from './AwardPicture';
import type { AwardId } from './award-files';
import { Icon } from './icons';
import { Word } from './kit';

const key = (k: string) => k as UiKey;
function noticeText(n: Notice) {
  switch (n.kind) {
    case 'badge':
      return t('gotBadge', { name: t(key(`badge-${n.value}`)) });
    case 'rank':
      return t('gotRank', { name: t(key(`rank-${n.value}`)) });
    case 'upgrade':
      return t('gotUpgrade', { name: t(key(`upgrade-${n.value}`)) });
    case 'mission': {
      const m = mission(n.value);
      return m ? `${t('missionDone')} ${say(m.done)}` : t('missionDone');
    }
    case 'scan':
      return t('scanned', { name: creature(n.value).name });
    case 'fact':
      return t('newFact', { name: creature(n.value.split(':')[0]).name });
    case 'sound':
      return useGame.getState().profiles.some((p) => p.scanned.includes(n.value))
        ? t('hearName', { name: creature(n.value).name })
        : t('hearAnimal');
    case 'info':
      return t(key(n.value));
  }
}
function Notices() {
  const list = useGame((s) => s.notices);
  const quiet = useGame((s) => s.settings.quiet);
  const last = list.at(-1);
  useEffect(() => {
    if (!last) return;
    if (['badge', 'rank', 'upgrade', 'mission'].includes(last.kind)) play('reward');
    const id = setTimeout(() => dismiss(last.id), 7000);
    return () => clearTimeout(id);
  }, [last]);
  return (
    <div className={`notices ${quiet || prefersLessMotion() ? 'still' : ''}`} role="status">
      {list.map((n) => (
        <button key={n.id} type="button" className={`notice ${n.kind}`} onClick={() => dismiss(n.id)}>
          {n.kind === 'badge' || n.kind === 'upgrade' ? (
            <AwardPicture id={`${n.kind}-${n.value}` as AwardId} size={72} />
          ) : (
            <Icon
              name={
                {
                  rank: 'flag',
                  mission: 'tick',
                  scan: 'tick',
                  fact: 'book',
                  sound: 'speak',
                  info: 'compass',
                }[n.kind]
              }
            />
          )}
          <span>{noticeText(n)}</span>
        </button>
      ))}
    </div>
  );
}
function Captions() {
  const { line, paused, spoken } = useSpeech();
  const s = useGame((g) => g.settings);
  return (
    <>
      <div className="visually-hidden" aria-live="polite" data-testid="spoken">
        {spoken}
      </div>
      {/* Without captions the words go, but the voice can still be paused, repeated and stopped. */}
      {line && (s.captions || s.narration || line.kind === 'describe') && (
        <div
          className={`captions ${line.kind} ${s.captions ? '' : 'wordless'}`}
          style={{ fontSize: `${s.captionSize}em` }}
        >
          {s.captions && (
            <p>
              {line.kind === 'captain' && (
                <b>
                  <Word id="captain">{t('captain')}: </Word>
                </b>
              )}
              {line.caption}
            </p>
          )}
          <div>
            <Round
              icon={paused ? 'play' : 'pause'}
              onClick={togglePause}
              label={t(paused ? 'resume' : 'pause')}
            />
            <Round icon="again" onClick={repeat} label={t('repeat')} />
            <Round icon="close" onClick={hush} label={t('stopReading')} />
          </div>
        </div>
      )}
    </>
  );
}

const Round = ({ icon, label, onClick }: { icon: string; label: string; onClick: () => void }) => (
  <button type="button" className="btn round" onClick={onClick} aria-label={label}>
    <Icon name={icon} />
  </button>
);
/** Shown over whichever page is open. The browser puts an open page above everything else, so it carries its own copy. */
export const Overlays = () => (
  <>
    <Notices />
    <Captions />
  </>
);
