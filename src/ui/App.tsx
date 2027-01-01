import { Suspense, lazy, useEffect, useState } from 'react';
import { changeVoice, loadPack, loadVoices } from '../audio/speech';
import { t } from '../content';
import { Perf } from './Perf';
import { keepVoice, startOffline } from '../game/offline';
import { session } from '../game/session';
import { prefersLessMotion, useGame, useProfile } from '../game/store';
import { listenUnlock } from './unlock-key';
import { ActivityPage, Activities } from './Activities';
import { Boat, Missions, PlanDive, WorldMap } from './Boat';
import { DiveScreen } from './DiveHud';
import { Assist } from './Assist';
import { readLink } from './link';
import { AfterDive, CreaturePage, Logbook, QuizPage, SizePage } from './Logbook';
import { Awards } from './Awards';
import { Credits, Grownups, Photos, Sources } from './More';
import { Locker } from './Locker';
import { Overlays } from './Overlays';
import { Safe } from './Safe';
import { SiteFooter, isPolicy } from './SiteFooter';
import { Settings } from './Settings';
import { Title } from './Title';
import { Button } from './kit';

const BoatScene = lazy(() => import('../world/BoatScene'));
const Policy = lazy(() => import('./Policies'));

function Panels() {
  const { panel, panelArg: arg } = useGame();
  const p = useProfile();
  switch (panel) {
    case 'settings':
      return <Settings />;
    case 'grownups':
      return <Grownups />;
    case 'policy':
      return isPolicy(arg) ? (
        <Suspense>
          <Policy id={arg} />
        </Suspense>
      ) : null;
    case 'credits':
      return <Credits />;
    case 'sources':
      return <Sources />;
  }
  if (!p) return null;
  switch (panel) {
    case 'map':
      return <WorldMap />;
    case 'plan':
      return <PlanDive key={arg} siteId={arg ?? 'reef'} />;
    case 'missions':
      return <Missions />;
    case 'logbook':
      return <Logbook />;
    case 'creature':
      return <CreaturePage key={arg} id={arg!} />;
    case 'size':
      return <SizePage id={arg} />;
    case 'quiz':
      return <QuizPage />;
    case 'after':
      return <AfterDive />;
    case 'awards':
      return <Awards />;
    case 'locker':
      return <Locker />;
    case 'photos':
      return <Photos />;
    case 'activities':
      return <Activities />;
    case 'activity':
      return <ActivityPage key={arg} arg={arg!} />;
    default:
      return null;
  }
}

export function App() {
  const { screen, panel, plan, settings: s } = useGame();
  const [update, setUpdate] = useState<(() => void) | null>(null);
  useEffect(() => {
    startOffline((apply) => setUpdate(() => apply));
    readLink();
    addEventListener('hashchange', readLink);
    return () => removeEventListener('hashchange', readLink);
  }, []);
  useEffect(listenUnlock, []);
  useEffect(() => {
    const el = document.documentElement;
    el.style.fontSize = `${s.textSize * 100}%`;
    el.dataset.font = s.readableFont ? 'readable' : '';
    el.dataset.motion = prefersLessMotion() ? 'less' : '';
    el.lang = s.language === 'en' ? 'en-GB' : s.language;
  }, [s]);
  // Each language has its own narration, so the recordings change with it.
  useEffect(() => {
    changeVoice();
    void loadPack('core');
    if (session.dive) loadVoices(session.dive);
    if (session.dive && session.course) void loadPack(`act-${session.course.id}`);
    return keepVoice(s.language);
  }, [s.language]);
  // A Dive waits while a page is open, so there is always time to read.
  useEffect(() => {
    session.paused = !!panel;
    if (panel) session.controls.release();
  }, [panel]);
  return (
    <>
      {screen !== 'dive' && (
        <Safe instead={<div className="sky" />}>
          <Suspense fallback={<div className="sky" />}>
            <BoatScene quiet={!!panel} />
          </Suspense>
        </Safe>
      )}
      {screen === 'title' && <Title />}
      {screen === 'boat' && <Boat />}
      {/* The practice pool starts again when its vehicle changes. */}
      {screen === 'dive' && <DiveScreen key={plan.extra === 'pool' ? plan.way : ''} />}
      {screen !== 'dive' && <SiteFooter />}
      <Panels />
      {!panel && <Overlays />}
      <Assist />
      {location.hash === '#perf' && <Perf />}
      {update && screen !== 'dive' && (
        <div className="update" role="status">
          {t('updateReady')}{' '}
          <Button
            onClick={() => {
              navigator.serviceWorker.addEventListener('controllerchange', () => location.reload(), {
                once: true,
              });
              update();
            }}
          >
            {t('updateNow')}
          </Button>
          <Button kind="quiet" onClick={() => setUpdate(null)}>
            {t('later')}
          </Button>
        </div>
      )}
    </>
  );
}
