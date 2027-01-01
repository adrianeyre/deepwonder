import { useEffect, useRef, useState, type ReactNode } from 'react';
import { say, t, type Text } from '../content';
import { Stage, newClock, stageLabel, useTick, type Clock, type StageProps } from '../world/Stage';
import { Button, Fact, Facts, Slider, type Note } from './kit';

export { Cast, Dots, SAND, Stage, floorAt, newClock, useScene, useClock } from '../world/Stage';
export type { Clock, Pose } from '../world/Stage';
export { Prop } from '../world/Place';

export interface EncounterData {
  scene: Text;
  /** What is happening, in words, at each part of the scene. */
  parts: (Note & { from: number })[];
  notes: Note[];
}

/** A scene that plays from start to finish. It can be paused, slowed, repeated and moved by hand. */
export function Encounter({
  data,
  length,
  finish,
  slow,
  children,
  above,
  after,
  clock: given,
  ...stage
}: Omit<StageProps, 'clock' | 'label'> & {
  data: EncounterData;
  length: number;
  finish: () => void;
  /** Offers slow motion at this speed. */
  slow?: number;
  /** Something to do before the scene. */
  above?: ReactNode;
  after?: ReactNode;
  clock?: React.RefObject<Clock>;
}) {
  const own = useRef(newClock(length));
  const clock = given ?? own;
  const k = useTick(clock);
  const [playing, setPlaying] = useState(true);
  const [gentle, setGentle] = useState(false);
  const done = useRef(false);
  useEffect(() => {
    if (k < 0.97 || done.current) return;
    done.current = true;
    finish();
  }, [k, finish]);
  const part = [...data.parts].reverse().find((p) => k >= p.from) ?? data.parts[0];
  return (
    <div>
      {above}
      <Stage {...stage} clock={clock} label={`${stageLabel(say(data.scene))} ${say(part.text)}`}>
        {children}
      </Stage>
      <div className="row wrap">
        <Button
          icon={playing ? 'pause' : 'play'}
          onClick={() => {
            if (clock.current.k >= 1) clock.current.s = 0;
            clock.current.playing = !playing;
            setPlaying(!playing);
          }}
        >
          {t(playing ? 'pause' : 'play')}
        </Button>
        <Button
          icon="again"
          onClick={() => {
            clock.current.s = 0;
            clock.current.playing = true;
            setPlaying(true);
          }}
        >
          {t('startAgain')}
        </Button>
        {slow && (
          <Button
            aria-pressed={gentle}
            onClick={() => {
              clock.current.rate = gentle ? 1 : slow;
              setGentle(!gentle);
            }}
          >
            {t('slowMotion')}
          </Button>
        )}
      </div>
      <Slider
        label={t('partOfScene')}
        value={Math.round(k * 100)}
        set={(v) => {
          clock.current.s = (v / 100) * clock.current.length;
          clock.current.k = v / 100;
        }}
        min={0}
        max={100}
        step={1}
      />
      <div aria-live="polite">
        <Fact note={part} />
      </div>
      {after}
      <h3>{t('whatWeKnow')}</h3>
      <Facts notes={data.notes} />
    </div>
  );
}
