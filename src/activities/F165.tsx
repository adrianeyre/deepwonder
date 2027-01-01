import { Chart, type Text } from './c-shared';
import { ReadButton, Say, Story, type ActivityProps } from './kit';
import type { StoryNode } from './kit';
import { say, site } from '../content';

const ROUTE = ['bluewater', 'antarctic', 'deep', 'vents'];
export default function F165({ data, finish }: ActivityProps) {
  const d = data as unknown as {
    free: Text;
    map: Text;
    start: string;
    nodes: Record<string, StoryNode & { site: string }>;
  };
  return (
    <>
      <p className="note">
        <Say text={d.free} /> <ReadButton small text={d.free} />
      </p>
      <Story
        id="F165"
        start={d.start}
        nodes={d.nodes}
        finish={finish}
        art={(at) => {
          const here = ROUTE.indexOf(d.nodes[at].site);
          const stops = ROUTE.map((s) => site(s).position);
          return (
            <Chart
              box={[-110, -78, 10, 60]}
              tall={36}
              label={`${say(d.map)}: ${site(ROUTE[here]).name}`}
              line={stops}
              past={stops.slice(0, here + 1)}
              marks={ROUTE.map((s, i) => ({
                at: site(s).position,
                here: i === here,
                done: i < here,
                name: i === here ? site(s).name : undefined,
              }))}
            />
          );
        }}
      />
    </>
  );
}
