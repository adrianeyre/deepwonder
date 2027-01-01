import { useState } from 'react';
import { say, site, t } from '../content';
import { MAP_CELLS } from '../game/quest';
import { useProfile } from '../game/store';
import { drawRelief } from '../ui/relief';
import type { ActivityProps } from './index';
import { Courses, type DiveActivity } from './dives';
import { Drawing, Slider } from './kit';

/** The maps that the Player has made, drawn as solid blocks. Gaps are left empty. */
export default function F62({ data }: ActivityProps) {
  const d = data as DiveActivity;
  const maps = ((useProfile()?.made.F62 as { maps?: Record<string, number[]> } | undefined)?.maps ??
    {}) as Record<string, number[]>;
  return (
    <Courses data={d}>
      {d.courses
        .filter((c) => Array.isArray(maps[c.site]))
        .map((c) => (
          <Relief key={c.site} id={c.site} cells={maps[c.site]} name={say(c.name)} />
        ))}
    </Courses>
  );
}

function Relief({ id, cells, name }: { id: string; cells: number[]; name: string }) {
  const [turn, setTurn] = useState(35);
  const land = site(id).terrain;
  const has = new Set(cells);
  const found = Math.round((has.size / (MAP_CELLS * MAP_CELLS)) * 100);
  return (
    <section className="card">
      <h3>{name}</h3>
      <Drawing
        label={t('mapOf', { name: site(id).name, percent: found })}
        draw={(g, _s, w, h) => void drawRelief(g, w, h, land, has, turn)}
      />
      <Slider label={t('turnMap')} value={turn} set={setTurn} min={0} max={360} step={5} />
      <p>{t('mapFound', { percent: found })}</p>
    </section>
  );
}
