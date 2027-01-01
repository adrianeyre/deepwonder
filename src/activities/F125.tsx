import { Canvas, useFrame } from '@react-three/fiber';
import { useRef, useState } from 'react';
import * as THREE from 'three';
import { creature } from '../content';
import { Clear, Model } from '../world/CreatureView';
import { Zoom } from '../world/zoom';
import { Found, Lead, words, type Words } from './a-shared';
import { Choice, ReadButton, Say, Toggle, type ActivityProps, type Text } from './kit';

type View = 'above' | 'below' | 'side';
interface Data extends Words {
  lead: Text;
  animals: string[];
  views: Record<View, Text>;
}
const GREY = new THREE.Color('#8b999f');
/** Swaps the painted skin for one plain grey, and puts it back again. */
function Paint({ plain, children }: { plain: boolean; children: React.ReactNode }) {
  const group = useRef<THREE.Group>(null);
  useFrame(() => {
    group.current?.traverse((o) => {
      const m = (o as THREE.Mesh).material as THREE.MeshStandardMaterial | undefined;
      if (!m || o.userData.plain === plain) return;
      o.userData.first ??= { map: m.map, color: m.color.clone(), vertexColors: m.vertexColors };
      o.userData.plain = plain;
      const f = o.userData.first as Pick<THREE.MeshStandardMaterial, 'map' | 'color' | 'vertexColors'>;
      m.map = plain ? null : f.map;
      m.color.copy(plain ? GREY : f.color);
      m.vertexColors = plain ? false : f.vertexColors;
      m.needsUpdate = true;
    });
  });
  return <group ref={group}>{children}</group>;
}
/** Turns the animal to the chosen side. It turns at once with reduced motion only by being quick, never by flashing. */
function Turn({ view, children }: { view: View; children: React.ReactNode }) {
  const group = useRef<THREE.Group>(null);
  useFrame((_, dt) => {
    const g = group.current;
    if (!g) return;
    const x = view === 'above' ? Math.PI / 2 : view === 'below' ? -Math.PI / 2 : 0;
    g.rotation.x += (x - g.rotation.x) * Math.min(1, dt * 4);
  });
  return <group ref={group}>{children}</group>;
}
/** The sun turns with the animal, so that it always shines on its back. */
function Sun() {
  return (
    <>
      <directionalLight position={[0.4, 5, 0.6]} intensity={2.8} />
      <hemisphereLight args={['#eaf8fc', '#a5c9d4', 2.4]} />
    </>
  );
}
const BACK: Record<View, string> = {
  above: 'radial-gradient(circle at 50% 50%, #0d4a60, #05222f)',
  below: 'radial-gradient(circle at 50% 40%, #f2fcff, #9edcea 55%, #4fa9c0)',
  side: 'linear-gradient(#8fd6e6, #2a86a0 55%, #0b465a)',
};

export default function F125({ data, finish }: ActivityProps) {
  const d = data as Data;
  const w = words(d);
  const [id, setId] = useState(d.animals[0]);
  const [view, setView] = useState<View>('side');
  const [colour, setColour] = useState(true);
  const [seen, setSeen] = useState<View[]>(['side']);
  const look = (v: View) => {
    setView(v);
    if (seen.includes(v)) return;
    setSeen([...seen, v]);
    if (seen.length === 2) finish();
  };
  return (
    <>
      <Lead text={d.lead} />
      <Choice
        label={w('who')}
        value={id}
        set={setId}
        options={d.animals.map((v) => ({ value: v, label: creature(v).name }))}
      />
      <figure
        aria-label={w('pic', {
          name: creature(id).name,
          from: w(view).toLowerCase(),
          col: w(colour ? 'on' : 'off'),
        })}
        style={{
          margin: 0,
          height: 'min(52vh, 420px)',
          borderRadius: 16,
          overflow: 'hidden',
          background: BACK[view],
        }}
      >
        <Canvas camera={{ position: [0, 0, 1.45], fov: 34, near: 0.01 }} dpr={[1, 2]}>
          <Clear />
          <Zoom />
          <Turn view={view}>
            <Sun />
            <Paint key={id} plain={!colour}>
              <group rotation-y={Math.PI / 2}>
                <Model id={id} />
              </group>
            </Paint>
          </Turn>
        </Canvas>
      </figure>
      <Choice
        label={w('from')}
        value={view}
        set={look}
        options={(['above', 'below', 'side'] as const).map((v) => ({ value: v, label: w(v) }))}
      />
      <Toggle label={w('colour')} note={w('colourNote')} on={colour} set={setColour} />
      <p className="note" aria-live="polite">
        <Say text={d.views[view]} /> <ReadButton small text={d.views[view]} />
      </p>
      <p className="a-small">{w('seen', { n: seen.length })}</p>
      {seen.length === 3 && <Found notes={d.facts} />}
    </>
  );
}
