import { useRef, useState } from 'react';
import { say, type Text } from '../content';
import { Cuttlefish, type Skin } from '../world/Skin';
import type { ActivityProps } from './index';
import { SAND, Stage, floorAt, newClock } from './encounter';
import { Choice, Facts, Rounds, Say, type Note, type Round } from './kit';

const Y = floorAt({ land: SAND }, 0, 0);
interface Data {
  scene: Text;
  free: Text;
  decode: Text;
  patterns: { id: Skin; name: Text; words: Text }[];
  rounds: Round[];
  notes: Note[];
}
export default function F115({ data, finish }: ActivityProps) {
  const d = data as Data;
  const [skin, setSkin] = useState<Skin>('plain');
  const p = d.patterns.find((x) => x.id === skin)!;
  return (
    <div>
      <h3>{say(d.free)}</h3>
      <Picture d={d} skin={skin} />
      <Choice
        label={say(d.free)}
        value={skin}
        set={setSkin}
        options={d.patterns.map((x) => ({ value: x.id, label: say(x.name) }))}
      />
      <p className="note" aria-live="polite">
        <Say text={p.words} />
      </p>
      <h3>{say(d.decode)}</h3>
      <Rounds list={d.rounds} finish={finish} picture={(r) => <Picture d={d} skin={r.id as Skin} words />} />
      <Facts notes={d.notes} />
    </div>
  );
}
function Picture({ d, skin, words }: { d: Data; skin: Skin; words?: boolean }) {
  const clock = useRef(newClock(1000));
  const p = d.patterns.find((x) => x.id === skin)!;
  return (
    <>
      <Stage
        className="wide"
        clock={clock}
        label={`${say(d.scene)}. ${say(p.words)}`}
        land={SAND}
        flora={[]}
        water={{ depth: 7, visibility: 32, colour: '#1a8ba6' }}
        view={() => ({ at: [0.5, Y + 1.0, 0.62], look: [0, Y + 0.34, 0] })}
      >
        <Cuttlefish skin={skin} y={Y + 0.34} />
      </Stage>
      {words && (
        <p className="note">
          <Say text={p.words} />
        </p>
      )}
    </>
  );
}
