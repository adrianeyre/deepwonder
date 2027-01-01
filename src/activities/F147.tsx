import { useState } from 'react';
import { z } from 'zod';
import { SITES, site as siteOf } from '../content';
import { isOpen } from '../game/progress';
import { session } from '../game/session';
import { openPanel, setPlan, useGame, useProfile } from '../game/store';
import { seabed } from '../sim/terrain';
import { Button, Dropdown, useMade, type ActivityProps } from './kit';
import { Pad, SeaMap, TextBox, clean, depthAt, uid, words, type Ui } from './D-shared';

export const PinShape = z.object({
  pins: z
    .array(
      z.object({
        id: z.string().max(12),
        name: z.string().max(30),
        site: z.string().max(40),
        pos: z.tuple([z.number(), z.number(), z.number()]),
      }),
    )
    .max(40),
});
type Pins = z.infer<typeof PinShape>;
const EMPTY: Pins = { pins: [] };

export default function F147({ data, finish }: ActivityProps) {
  const w = words((data as { ui: Ui }).ui);
  const p = useProfile();
  const last = useGame((s) => s.lastDive);
  const [made, save] = useMade('F147', PinShape, EMPTY);
  const [id, setId] = useState(last?.site ?? made.pins[0]?.site ?? 'reef');
  const s = siteOf(id) ?? SITES[0];
  const [at, setAt] = useState<[number, number]>([0, s.terrain.half * 0.3]);
  const [name, setName] = useState('');
  const pins = made.pins.filter((x) => x.site === s.id);
  const other = made.pins.length - pins.length;
  const here = Math.round(depthAt(s, ...at));
  const move = (dx: number, dy: number) => {
    const h = s.terrain.half;
    const keep = (v: number) => Math.max(-h + 3, Math.min(h - 3, v));
    setAt([keep(at[0] + (dx * h) / 15), keep(at[1] + (dy * h) / 15)]);
  };
  const track = last?.site === s.id ? last.track.map(([x, , y]): [number, number] => [x, y]) : [];
  return (
    <div>
      <p className="note">{w('stay')}</p>
      <Dropdown
        label={w('site')}
        value={s.id}
        set={(v) => {
          setId(v);
          setAt([0, siteOf(v).terrain.half * 0.3]);
        }}
        options={SITES.map((x) => ({ value: x.id, label: x.name }))}
      />
      <div className="grid">
        <div>
          <SeaMap
            site={s}
            at={at}
            move={(x, y) => setAt([x, y])}
            path={track}
            marks={pins.map((x, i) => ({ x: x.pos[0], z: x.pos[2], text: String(i + 1) }))}
            label={w('map', { site: s.name, d: here })}
          />
          {track.length > 1 && <small>{w('last')}</small>}
        </div>
        <div>
          <div className="row wrap">
            <Pad move={move} labels={[w('up'), w('down'), w('left'), w('right')]} />
            <p>{w('here', { d: here })}</p>
          </div>
          <TextBox label={w('name')} value={name} max={30} set={setName} />
          <Button
            kind="main"
            icon="flag"
            disabled={made.pins.length >= 40}
            onClick={() => {
              const y = Math.min(-1.5, seabed(s.terrain, ...at) + 2);
              save({
                pins: [
                  ...made.pins,
                  {
                    id: uid(),
                    name: clean(name.trim() || w('unnamed', { n: pins.length + 1 }), 30),
                    site: s.id,
                    pos: [at[0], y, at[1]].map((v) => Math.round(v * 10) / 10) as [number, number, number],
                  },
                ],
              });
              setName('');
              finish();
            }}
          >
            {w('add')}
          </Button>
          {made.pins.length >= 40 && <p>{w('full')}</p>}
          <h3>{w('list')}</h3>
          {pins.length === 0 && <p>{w('none')}</p>}
          <ol style={{ paddingLeft: '1.4rem' }}>
            {pins.map((x) => (
              <li key={x.id} className="entry">
                <TextBox
                  label={w('edit', { name: x.name })}
                  value={x.name}
                  max={30}
                  set={(v) => save({ pins: made.pins.map((y) => (y.id === x.id ? { ...y, name: v } : y)) })}
                />
                <small>{w('deep', { d: Math.round(depthAt(s, x.pos[0], x.pos[2])) })}</small>
                <div className="row wrap">
                  <Button
                    icon="map"
                    aria-label={w('show', { name: x.name })}
                    onClick={() => setAt([x.pos[0], x.pos[2]])}
                  />
                  {p && isOpen(p, s) && (
                    <Button
                      icon="down"
                      onClick={() => {
                        setPlan({ site: s.id, way: s.ways[0] });
                        session.from = { x: x.pos[0], z: x.pos[2] };
                        openPanel('plan', s.id);
                      }}
                    >
                      {w('dive', { name: x.name })}
                    </Button>
                  )}
                  <Button
                    kind="quiet"
                    icon="bin"
                    aria-label={w('del', { name: x.name })}
                    onClick={() => save({ pins: made.pins.filter((y) => y.id !== x.id) })}
                  />
                </div>
              </li>
            ))}
          </ol>
          {other > 0 && <p>{w('other', { n: other })}</p>}
        </div>
      </div>
    </div>
  );
}
