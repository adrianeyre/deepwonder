import { Roll, Stage, type Act } from '../stageshow';
import { Creature, Gauge, Gauges, metres } from './parts';

// What changes on the way down: the light, the name of the Zone and who lives there.

interface S {
  stop: 0 | 1 | 2;
  depth: number;
}
const STOPS = [40, 600, 3200] as const;

/** The Zone at a depth, so the name changes as its edge goes by. */
const zoneAt = (depth: number) =>
  depth < 200 ? 'Sunlight Zone' : depth < 1000 ? 'Twilight Zone' : 'Midnight Zone';

/** How far down the picture each stop is, in stage pixels, as in the styles. */
const DOWN = [0, 690, 1400] as const;
const depthAt = (y: number) =>
  y < DOWN[1]
    ? STOPS[0] + (y / DOWN[1]) * (STOPS[1] - STOPS[0])
    : STOPS[1] + ((y - DOWN[1]) / (DOWN[2] - DOWN[1])) * (STOPS[2] - STOPS[1]);

/** The gauge counts as the water goes by, a few times a second, as it does on a Dive. */
async function go(a: Act<S>, stop: S['stop']) {
  const from = DOWN[stop === 0 ? 2 : ((stop - 1) as S['stop'])];
  const to = DOWN[stop];
  await a.set({ stop });
  for (let i = 1; i <= 24; i++) {
    await a.wait(90);
    const t = i / 24;
    const k = t * t * (3 - 2 * t);
    a.put({ depth: Math.round(depthAt(from + (to - from) * k) / 10) * 10 });
  }
}
async function script(a: Act<S>) {
  await a.wait(1700);
  await go(a, 1);
  await a.wait(2600);
  await go(a, 2);
  await a.wait(2900);
  // Back up to the Boat, as every Dive ends.
  await go(a, 0);
  await a.wait(500);
}

export const DepthDemo = ({ moving }: { moving: boolean }) => (
  <Stage
    width={456}
    height={400}
    compact={{ below: 420, width: 358, height: 380 }}
    initial={{ stop: 0, depth: 40 }}
    poster={{ stop: 1, depth: 600 }}
    script={moving ? script : undefined}
    theme="dark"
    className="depth-demo"
  >
    {(s) => (
      <div className="depth-view" data-crop>
        <div className="depth-water" data-stop={s.stop}>
          <Creature id="sperm-whale" className="whale" />
          <Creature id="lanternfish" className="lantern-a" />
          <Creature id="lanternfish" className="lantern-b" />
          <Creature id="lanternfish" className="lantern-c" />
          <Creature id="anglerfish" className="angler" />
          <div className="lamp" />
          <Creature id="dumbo-octopus" className="dumbo" />
        </div>
        <Gauges>
          <Gauge label="Depth">
            <span className="gauge-big" data-typing>
              {metres(s.depth)}
            </span>
            <span className="gauge-zone">
              <Roll>{zoneAt(s.depth)}</Roll>
            </span>
          </Gauge>
        </Gauges>
      </div>
    )}
  </Stage>
);
