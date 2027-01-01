import { Canvas } from '@react-three/fiber';
import { useEffect, useState } from 'react';
import { z } from 'zod';
import { creature, site as siteOf, t } from '../content';
import { Clear, Model } from '../world/CreatureView';
import { Zoom } from '../world/zoom';
import { look } from '../world/looks';
import { loadModel, type Part } from '../world/models';
import { Button, Choice, Pic, Say, Toggle, useMade, useScanned, type ActivityProps, type Text } from './kit';
import { Tiles, words, type Ui } from './D-shared';

interface Data {
  ui: Ui;
  habitats: { id: string; name: Text; sites: string[] }[];
}
const Shape = z.object({ placed: z.record(z.string().max(60), z.string().max(20)) });
/** Holograms that fit in one view. */
const EACH = 6;
const EMPTY: z.infer<typeof Shape> = { placed: {} };

export default function F45({ data, finish }: ActivityProps) {
  const d = data as Data;
  const w = words(d.ui);
  const scanned = useScanned();
  const [made, save] = useMade('F45', Shape, EMPTY);
  const [tab, setTab] = useState<'arrange' | 'look' | 'size'>('arrange');
  const ids = [...new Set(['clownfish', 'green-turtle', ...scanned])].filter((x) => creature(x));
  const [pick, setPick] = useState<string | null>(null);
  const [tank, setTank] = useState(d.habitats[0].id);
  const [page, setPage] = useState(0);
  const [side, setSide] = useState<string[]>(ids.slice(0, 2));
  const [diver, setDiver] = useState(true);
  const left = ids.filter((x) => !made.placed[x]);
  const cur = pick && ids.includes(pick) ? pick : (left[0] ?? null);
  const inTank = ids.filter((x) => made.placed[x] === tank);
  const pages = Math.ceil(inTank.length / EACH);
  const at = pages ? page % pages : 0;
  const shown = inTank.slice(at * EACH, (at + 1) * EACH);
  return (
    <div>
      <p className="note">{w('free')}</p>
      <Choice
        label={w('hologram')}
        value={tab}
        set={setTab}
        options={[
          { value: 'arrange', label: w('arrange') },
          { value: 'look', label: w('look') },
          { value: 'size', label: w('size') },
        ]}
      />
      {tab === 'arrange' && (
        <>
          <h3>{w('shelf')}</h3>
          {left.length === 0 && <p>{w('none')}</p>}
          <Tiles
            label={w('pick')}
            value={cur}
            set={setPick}
            options={left.map((x) => ({
              value: x,
              label: creature(x).name,
              art: (
                <span style={GLOW}>
                  <Pic id={x} size={96} alt="" />
                </span>
              ),
            }))}
          />
          {cur && <p>{w('home', { site: siteOf(creature(cur).site).name })}</p>}
          <div className="row wrap">
            <Button
              onClick={() => {
                save({
                  placed: Object.fromEntries(
                    ids.map((x) => [
                      x,
                      d.habitats.find((h) => h.sites.includes(creature(x).site))?.id ?? 'open',
                    ]),
                  ),
                });
                finish();
              }}
            >
              {w('auto')}
            </Button>
            <Button kind="quiet" icon="again" onClick={() => save({ placed: {} })}>
              {w('clear')}
            </Button>
          </div>
          <h3>{w('where')}</h3>
          <div className="bins">
            {d.habitats.map((h) => (
              <section key={h.id} style={{ background: '#0b3446', color: '#fff' }}>
                <button
                  type="button"
                  className="btn"
                  disabled={!cur}
                  onClick={() => {
                    if (!cur) return;
                    save({ placed: { ...made.placed, [cur]: h.id } });
                    setPick(null);
                    if (left.length <= 1) finish();
                  }}
                >
                  <Say text={h.name} />
                </button>
                <ul style={{ listStyle: 'none', padding: 0, display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                  {ids
                    .filter((x) => made.placed[x] === h.id)
                    .map((x) => (
                      <li key={x}>
                        <button
                          type="button"
                          aria-pressed={cur === x}
                          onClick={() => setPick(x)}
                          style={{
                            background: 'none',
                            color: '#fff',
                            border: cur === x ? '3px solid #f2b632' : '1px solid #4f8ea3',
                            borderRadius: 10,
                            padding: 4,
                            minHeight: 44,
                            display: 'grid',
                            justifyItems: 'center',
                            fontSize: '0.875rem',
                          }}
                        >
                          <span style={GLOW}>
                            <Pic id={x} size={72} alt="" />
                          </span>
                          {creature(x).name}
                        </button>
                      </li>
                    ))}
                </ul>
              </section>
            ))}
          </div>
        </>
      )}
      {tab === 'look' && (
        <>
          <Tiles
            label={w('tank')}
            value={tank}
            set={(x) => {
              setTank(x);
              setPage(0);
            }}
            options={d.habitats.map((h) => ({ value: h.id, label: words({ x: h.name })('x') }))}
          />
          {inTank.length ? (
            <>
              <Holograms
                ids={shown}
                label={w('view', { names: shown.map((x) => creature(x).name).join(', ') })}
              />
              <p aria-live="polite">{shown.map((x) => creature(x).name).join(', ')}</p>
              {pages > 1 && (
                <Button onClick={() => setPage(at + 1)}>
                  {t('next')} · {t('roundOf', { n: at + 1, all: pages })}
                </Button>
              )}
            </>
          ) : (
            <p>{w('empty')}</p>
          )}
        </>
      )}
      {tab === 'size' && (
        <>
          <Tiles
            label={w('choose')}
            value={side}
            set={(x) =>
              setSide((s) => (s.includes(x) ? s.filter((y) => y !== x) : s.length < 4 ? [...s, x] : s))
            }
            options={ids.map((x) => ({ value: x, label: creature(x).name }))}
          />
          <Toggle label={w('diver')} on={diver} set={setDiver} />
          {side.length > 0 && <Compare ids={side} diver={diver} w={w} />}
        </>
      )}
    </div>
  );
}
const GLOW = {
  filter:
    'grayscale(1) sepia(1) hue-rotate(140deg) saturate(3) brightness(1.15) drop-shadow(0 0 5px #38c8e8)',
  background: '#062a38',
  borderRadius: 8,
};
const STAGE = {
  height: 'min(420px, 55vh)',
  borderRadius: 16,
  overflow: 'hidden',
  background: 'radial-gradient(circle at 50% 35%, #0f5068, #041e29)',
  margin: '0.8rem 0',
};
/** Models that carry their own light have a simpler material, which <Model hologram> cannot tint. */
const PLAIN = new Set(['octopus']);
const Holo = ({ id }: { id: string }) => (PLAIN.has(id) ? <Still id={id} /> : <Model id={id} hologram />);
function Still({ id }: { id: string }) {
  const [parts, setParts] = useState<Part[]>([]);
  useEffect(() => {
    let live = true;
    void loadModel(look(id).model ?? id, 0).then((p) => live && setParts(p));
    return () => {
      live = false;
    };
  }, [id]);
  return parts.map((p, i) => (
    <mesh key={i} geometry={p.geometry}>
      <meshStandardMaterial
        map={p.material.map}
        transparent
        opacity={0.55}
        emissive="#38c8e8"
        emissiveIntensity={0.55}
        depthWrite={false}
      />
    </mesh>
  ));
}
function Plinth({ x, z, r }: { x: number; z: number; r: number }) {
  return (
    <mesh position={[x, -0.62, z]}>
      <cylinderGeometry args={[r, r * 1.12, 0.08, 48]} />
      <meshBasicMaterial color="#38c8e8" transparent opacity={0.45} />
    </mesh>
  );
}
/** Each model is one metre long, so a group of them can stand in two rows at the same apparent size. */
function Holograms({ ids, label }: { ids: string[]; label: string }) {
  const cols = Math.min(3, ids.length);
  return (
    <figure style={STAGE} aria-label={label}>
      <Canvas key={ids.join()} camera={{ position: [0, 0.35, 2.9], fov: 42 }} dpr={[1, 2]}>
        <Clear />
        <Zoom />
        <hemisphereLight args={['#d8f6ff', '#2f7a90', 2]} />
        {ids.map((id, i) => {
          const row = Math.floor(i / cols);
          const n = Math.min(cols, ids.length - row * cols);
          const x = ((i % cols) - (n - 1) / 2) * 1.35;
          const z = -row * 1.5;
          return (
            <group key={id}>
              <Plinth x={x} z={z} r={0.42} />
              <group position={[x, row * 0.35, z]} rotation={[0.1, 2.1, 0]}>
                <Holo id={id} />
              </group>
            </group>
          );
        })}
      </Canvas>
    </figure>
  );
}
function Compare({ ids, diver, w }: { ids: string[]; diver: boolean; w: ReturnType<typeof words> }) {
  const all = ids
    .map((id) => ({ id, name: creature(id).name, m: creature(id).size.metres }))
    .sort((a, b) => b.m - a.m);
  const total = all.reduce((n, c) => n + c.m, 0) + (diver ? 0.9 : 0);
  const gap = total * 0.05;
  const width = total + gap * (all.length + 2);
  // A tidy number for each square of the background.
  const grid = [0.01, 0.05, 0.1, 0.5, 1, 5, 10].find((g) => width / g < 26) ?? 10;
  const show = (m: number) =>
    m < 1 ? w('cm', { n: Math.round(m * 1000) / 10 }) : w('metres', { n: Math.round(m * 10) / 10 });
  const start = (i: number) => -width / 2 + gap + all.slice(0, i).reduce((n, c) => n + c.m + gap, 0);
  const places = all.map((c, i) => ({ ...c, at: start(i) + c.m / 2 }));
  const names = [...all.map((c) => `${c.name}, ${show(c.m)}`), ...(diver ? [w('withDiver')] : [])].join('; ');
  const lines = Array.from({ length: 41 }, (_, i) => i - 20);
  return (
    <>
      <figure style={STAGE} aria-label={w('compare', { names })}>
        <Canvas
          key={`${ids.join()}${diver}`}
          orthographic
          dpr={[1, 2]}
          onCreated={({ camera, size }) => {
            camera.position.set(0, 0, 100);
            camera.zoom = Math.min(size.width / width, size.height / Math.max(width * 0.36, diver ? 2.1 : 0));
            camera.updateProjectionMatrix();
          }}
        >
          <Clear />
          <Zoom />
          <hemisphereLight args={['#d8f6ff', '#2f7a90', 2]} />
          {lines.map((i) => (
            <group key={i}>
              <mesh position={[i * grid, 0, -40]}>
                <planeGeometry args={[width / 900, width * 2]} />
                <meshBasicMaterial color="#2f7f98" />
              </mesh>
              <mesh position={[0, i * grid, -40]}>
                <planeGeometry args={[width * 2, width / 900]} />
                <meshBasicMaterial color="#2f7f98" />
              </mesh>
            </group>
          ))}
          {places.map((c) => (
            <group key={c.id} position={[c.at, 0, 0]} scale={c.m} rotation={[0.12, Math.PI / 2, 0]}>
              <Holo id={c.id} />
            </group>
          ))}
          {diver && (
            <group position={[start(all.length) + 0.4, 0, 0]}>
              <mesh position={[0, 0.72, 0]}>
                <sphereGeometry args={[0.14, 24, 16]} />
                <meshBasicMaterial color="#f2b632" />
              </mesh>
              <mesh position={[0, 0.22, 0]}>
                <capsuleGeometry args={[0.2, 0.42, 8, 20]} />
                <meshBasicMaterial color="#f2b632" />
              </mesh>
              {[-0.1, 0.1].map((a) => (
                <mesh key={a} position={[a, -0.48, 0]}>
                  <capsuleGeometry args={[0.08, 0.66, 6, 14]} />
                  <meshBasicMaterial color="#f2b632" />
                </mesh>
              ))}
            </group>
          )}
        </Canvas>
      </figure>
      <p>{names}</p>
      <p>{w('scale', { m: show(grid) })}</p>
    </>
  );
}
