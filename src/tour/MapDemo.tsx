import mapData from '../../content/map.json';
import { Popover, Segmented, Stage, type Act } from '../stageshow';
import { Creature, Gauge, Gauges } from './parts';

// Choose a place on the map, choose how to go, and be there.

interface S {
  card: boolean;
  way: 0 | 1;
  diving: boolean;
}
const START: S = { card: false, way: 1, diving: false };
const POSTER: S = { card: true, way: 0, diving: false };
const PLACES = [
  { id: 'reef', at: [146.5, -17.5] },
  { id: 'kelp', at: [-121.9, 36.6] },
  { id: 'antarctic', at: [-62.5, -64.8] },
] as const;

async function script(a: Act<S>) {
  await a.wait(700);
  await a.move('pin-reef');
  await a.wait(250);
  await a.click();
  await a.set({ card: true });
  await a.wait(700);
  await a.click({ at: 'scuba', x: 0.88, y: 0.7 });
  await a.set({ way: 0 });
  await a.wait(600);
  await a.click({ at: 'dive', x: 0.86, y: 0.7 });
  await a.set({ diving: true });
  await a.wait(700);
  await a.move('rest');
  // Everything goes back to the start while the water covers it.
  await a.snap({ card: false, way: 1 }, 'panel');
  await a.wait(2300);
  await a.set({ diving: false });
  await a.wait(900);
}

export const MapDemo = ({ moving }: { moving: boolean }) => (
  <Stage
    width={640}
    height={400}
    compact={{ below: 560, width: 358, height: 396 }}
    initial={START}
    poster={POSTER}
    script={moving ? script : undefined}
    cursor={{ at: 'rest', kind: 'pointer' }}
    fidelity="realistic"
    className="map-demo"
  >
    {(s) => (
      <>
        <div className="game-panel map-panel" data-target="panel">
          <div className="game-bar">World map</div>
          <div className="map-sea" data-crop>
            <div className="map-land">
              <svg viewBox="0 0 360 168" aria-hidden="true">
                <path d={mapData.path} />
              </svg>
              {PLACES.map(({ id, at: [x, y] }) => (
                <span
                  key={id}
                  className="map-pin"
                  data-target={`pin-${id}`}
                  data-cursor="hand"
                  data-chosen={id === 'reef' && s.card}
                  style={{ left: `${((x + 180) / 360) * 100}%`, top: `${((90 - y) / 168) * 100}%` }}
                />
              ))}
            </div>
            <Popover show={s.card} origin="right center" className="place-card">
              <div className="place-name">Tropical reef</div>
              <div className="place-where">Great Barrier Reef, Australia</div>
              <Segmented
                className="place-ways"
                items={['Scuba', 'Submarine']}
                value={s.way}
                targets={['scuba', 'submarine']}
                cursor="hand"
              />
              <span className="game-button" data-target="dive" data-cursor="hand">
                Dive
              </span>
            </Popover>
          </div>
        </div>
        <div className="arrive" data-show={s.diving}>
          <img className="plate" src="../tour/edge.webp" alt="" width={1120} height={700} />
          <Creature id="manta-ray" className="manta" />
          <Gauges>
            <Gauge label="Depth">
              <span className="gauge-big">2 m</span>
            </Gauge>
          </Gauges>
        </div>
        <span data-target="rest" className="map-rest" />
      </>
    )}
  </Stage>
);
