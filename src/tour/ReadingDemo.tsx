import clownfish from '../../content/creatures/clownfish.json';
import { Segmented, Stage, type Act } from '../stageshow';
import { Creature } from './parts';

// The same Fact at both reading levels, from the game's own content.

interface S {
  level: 0 | 1;
}
const FACTS = clownfish.facts.filter((f) => f.id === 'home' || f.id === 'change');

async function script(a: Act<S>) {
  await a.wait(1600);
  await a.click({ at: 'easy', x: 0.9, y: 0.74 });
  await a.set({ level: 0 });
  await a.wait(700);
  await a.move('rest');
  await a.wait(3300);
  await a.click({ at: 'full', x: 0.9, y: 0.74 });
  await a.set({ level: 1 });
  await a.wait(700);
  await a.move('rest');
  await a.wait(1500);
}

export const ReadingDemo = ({ moving }: { moving: boolean }) => (
  <Stage
    width={640}
    height={400}
    compact={{ below: 560, width: 358, height: 456 }}
    initial={{ level: 1 }}
    poster={{ level: 0 }}
    script={moving ? script : undefined}
    cursor={{ at: 'rest' }}
    fidelity="realistic"
    className="reading-demo"
  >
    {(s) => (
      <>
        <div className="game-panel reading-panel">
          <div className="game-bar">Clownfish</div>
          <div className="reading-body">
            <div className="reading-picture">
              <Creature id="clownfish" />
            </div>
            <div className="reading-words">
              <Segmented
                className="reading-level"
                items={['Easier reading', 'Full reading']}
                value={s.level}
                targets={['easy', 'full']}
                cursor="hand"
              />
              <div>
                {FACTS.map((f) => (
                  <div key={f.id} className="reading-fact">
                    <span data-on={s.level === 0}>{f.text.easy}</span>
                    <span data-on={s.level === 1}>{f.text.full}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
        <span data-target="rest" className="reading-rest" />
      </>
    )}
  </Stage>
);
