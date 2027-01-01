import { Stage, Toggle, type Act } from '../stageshow';
import { Creature } from './parts';

// One switch makes the water brighter and keeps the large animals away.

interface S {
  calm: boolean;
}
async function script(a: Act<S>) {
  await a.wait(1500);
  await a.click('calm');
  await a.set({ calm: true });
  await a.wait(800);
  await a.move('rest');
  await a.wait(3400);
  await a.click('calm');
  await a.set({ calm: false });
  await a.wait(800);
  await a.move('rest');
  await a.wait(1300);
}

export const CalmDemo = ({ moving }: { moving: boolean }) => (
  <Stage
    width={456}
    height={400}
    compact={{ below: 420, width: 358, height: 380 }}
    initial={{ calm: false }}
    poster={{ calm: true }}
    script={moving ? script : undefined}
    cursor={{ at: 'rest' }}
    fidelity="realistic"
    className="calm-demo"
  >
    {(s) => (
      <div className="calm-view" data-calm={s.calm} data-crop>
        <img className="plate" src="../tour/edge.webp" alt="" width={1120} height={700} />
        <div className="calm-dark" />
        <Creature id="blacktip-reef-shark" className="shark" />
        <div className="calm-card">
          <Toggle on={s.calm} data-target="calm" data-cursor="hand" />
          <div>
            <div className="calm-name">Calm Mode</div>
            <div className="calm-note">Brighter water, and large animals stay further away</div>
          </div>
        </div>
        <span data-target="rest" className="calm-rest" />
      </div>
    )}
  </Stage>
);
