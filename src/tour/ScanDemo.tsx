import { Count, Stage, Window, type Act } from '../stageshow';
import { Creature, Gauge, Gauges, metres, picture } from './parts';

// The heart of the game: turn to face an animal, keep it in view, and it joins the Logbook.

interface S {
  /** The diver has turned to face the turtle. */
  facing: boolean;
  scanning: boolean;
  scanned: boolean;
  book: boolean;
  found: number;
}
const START: S = { facing: false, scanning: false, scanned: false, book: false, found: 2 };
const POSTER: S = { facing: true, scanning: true, scanned: true, book: true, found: 3 };

const REEF = [
  'clownfish',
  'parrotfish',
  'green-turtle',
  'manta-ray',
  'octopus',
  'seahorse',
  'giant-clam',
  'blacktip-reef-shark',
  'bottlenose-dolphin',
];
const BEFORE = new Set(['clownfish', 'parrotfish']);

async function script(a: Act<S>) {
  await a.wait(900);
  await a.set({ facing: true });
  await a.wait(1700);
  a.mark('scan');
  await a.set({ scanning: true });
  await a.wait(2700);
  await a.set({ scanned: true });
  await a.wait(500);
  await a.set({ book: true });
  await a.wait(1000);
  await a.set({ found: 3 });
  await a.wait(3000);
  // The page is put away, and the diver looks round for the next animal.
  await a.set({ book: false, scanned: false, scanning: false });
  await a.wait(350);
  await a.set({ facing: false });
  await a.wait(1500);
  await a.snap(START);
}

export const ScanDemo = ({ moving }: { moving: boolean }) => (
  <Stage
    width={1040}
    height={540}
    compact={{ below: 760, width: 358, height: 540 }}
    initial={START}
    poster={POSTER}
    script={moving ? script : undefined}
    className="scan-demo"
  >
    {(s) => (
      <>
        <Window url="deepwonder.adrianeyre.co.uk" className="scan-window">
          <div className="scan-view" data-crop>
            <div className="scan-world" data-facing={s.facing}>
              <img className="plate" src="../tour/reef.webp" alt="" width={1120} height={700} />
              <Creature id="parrotfish" className="far-fish" />
              <div className="turtle">
                <Creature id="green-turtle" />
              </div>
            </div>
            <Gauges>
              <Gauge label="Depth">
                <Count className="gauge-big" value={6} format={metres} />
              </Gauge>
              <Gauge label="Air">
                <Count className="gauge-big" value={94} format={(n) => `${n}%`} />
              </Gauge>
            </Gauges>
            <div className="ring" data-on={s.scanning} data-done={s.scanned}>
              <svg viewBox="0 0 100 100" aria-hidden="true">
                <circle className="ring-back" cx="50" cy="50" r="46" />
                <circle className="ring-fill" cx="50" cy="50" r="46" pathLength="1" />
              </svg>
              <span>Green turtle</span>
            </div>
          </div>
        </Window>
        <div className="book" data-show={s.book}>
          <div className="book-title">Tropical reef</div>
          <div className="book-count">
            <Count value={s.found} /> of {REEF.length} found
          </div>
          <div className="book-grid">
            {REEF.map((id) => (
              <span
                key={id}
                className="book-tile"
                data-found={BEFORE.has(id) || (s.found > 2 && id === 'green-turtle')}
              >
                <img src={picture(id)} alt="" width={480} height={360} />
              </span>
            ))}
          </div>
        </div>
      </>
    )}
  </Stage>
);
