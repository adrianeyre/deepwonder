import { useFrame, useThree } from '@react-three/fiber';
import { useEffect, useMemo, useRef, useState } from 'react';
import * as THREE from 'three';
import { z } from 'zod';
import { SITES, say, t, type Text } from '../content';
import { isOpen } from '../game/progress';
import { saveMade, useGame, useProfile } from '../game/store';
import { seabed } from '../sim/terrain';
import { Pace, SHARPNESS, Step, chooseRate, makeBlink, turned, type Spot } from '../world/headset';
import { guess } from '../world/quality';
import type { ActivityProps } from './index';
import { Cast, Stage, newClock } from './encounter';
import { Button, Choice, Facts, Good, Say, Toggle, type Note } from './kit';

/** What each view shows: a place to float, and the animals that swim there. */
const VIEWS: Record<
  string,
  { at: [number, number]; up: number; cast: { id: string; n: number; far: number; up: number }[] }
> = {
  reef: {
    at: [0, 22],
    up: 2.2,
    cast: [
      { id: 'bigeye-trevally', n: 34, far: 7, up: 3 },
      { id: 'green-turtle', n: 1, far: 5, up: 1.4 },
      { id: 'manta-ray', n: 2, far: 12, up: 5 },
    ],
  },
  kelp: {
    at: [0, 20],
    up: 2.4,
    cast: [
      { id: 'garibaldi', n: 6, far: 4, up: 1 },
      { id: 'california-sea-lion', n: 2, far: 8, up: 3 },
      { id: 'leopard-shark', n: 2, far: 7, up: 0.6 },
    ],
  },
  antarctic: {
    at: [0, 30],
    up: 3,
    cast: [
      { id: 'emperor-penguin', n: 7, far: 7, up: 4 },
      { id: 'weddell-seal', n: 1, far: 8, up: 2 },
      { id: 'icefish', n: 3, far: 4, up: 0.5 },
    ],
  },
};
const Comfort = z.object({ hops: z.boolean(), far: z.number(), turns: z.boolean() });
type Comfort = z.infer<typeof Comfort>;
/** The most comfortable choice is where everybody starts: no movement at all. */
const STILL: Comfort = { hops: false, far: 1, turns: false };
const TURN = Math.PI / 6;

type HeadsetSession = XRSession & {
  supportedFrameRates?: Float32Array;
  updateTargetFrameRate?: (n: number) => Promise<void>;
};
interface XR {
  isSessionSupported: (m: string) => Promise<boolean>;
  requestSession: (m: string, o: object) => Promise<HeadsetSession>;
}
const xr = () => (navigator as unknown as { xr?: XR }).xr;

const place = (s: Spot) => [s.x, s.z, s.turn].map((n) => n.toFixed(3)).join(' ');
/** Puts the viewer's head at the chosen spot while a headset is in use, and puts the camera back afterwards. */
function Headset({
  spot,
  height,
  comfort,
  hop,
  pace,
  ready,
}: {
  spot: React.RefObject<Spot>;
  height: number;
  comfort: Comfort;
  /** Tries to move, and says whether there was room. */
  hop: (x: number, z: number) => boolean;
  pace: React.RefObject<Pace>;
  ready: (gl: THREE.WebGLRenderer) => void;
}) {
  const { gl, camera, scene } = useThree();
  const rig = useMemo(() => new THREE.Group(), []);
  const blink = useMemo(() => makeBlink(), []);
  const stick = useRef(new Step());
  const latest = useRef({ comfort, hop });
  useEffect(() => {
    latest.current = { comfort, hop };
  });
  useEffect(() => ready(gl), [gl, ready]);
  useEffect(() => {
    const cover = blink.material;
    const hands = [0, 1].map((i) => gl.xr.getController(i));
    const press = () => {
      const { comfort: c, hop: go } = latest.current;
      // While the picture is still dark from the last hop, another would only confuse.
      if (!c.hops || cover.opacity > 0.05) return;
      const f = gl.xr.getCamera().getWorldDirection(new THREE.Vector3());
      const flat = Math.hypot(f.x, f.z);
      if (flat > 0.1 && go((f.x / flat) * c.far, (f.z / flat) * c.far)) cover.opacity = 1;
    };
    const lens = camera as THREE.PerspectiveCamera;
    const fov = lens.fov;
    const start = () => {
      scene.add(rig);
      rig.add(camera, blink);
    };
    const end = () => {
      scene.remove(rig);
      rig.remove(camera, blink);
      // The headset changes the lens and the place of the camera. Both go back to the spot that was left.
      lens.fov = fov;
      lens.updateProjectionMatrix();
      camera.position.set(spot.current.x, height, spot.current.z);
      cover.opacity = 0;
    };
    gl.xr.addEventListener('sessionstart', start);
    gl.xr.addEventListener('sessionend', end);
    for (const h of hands) h.addEventListener('select', press);
    return () => {
      gl.xr.removeEventListener('sessionstart', start);
      gl.xr.removeEventListener('sessionend', end);
      for (const h of hands) h.removeEventListener('select', press);
      // Closing the page while the headset is on also leaves the headset.
      void gl.xr.getSession()?.end();
      blink.geometry.dispose();
      cover.dispose();
    };
  }, [gl, camera, scene, rig, blink, spot, height]);
  useFrame((_, dt) => {
    // Written on the picture itself, so that a test can see where the viewer is.
    gl.domElement.dataset.spot = place(spot.current);
    if (!gl.xr.isPresenting) return;
    const cover = blink.material;
    cover.opacity = Math.max(0, cover.opacity - dt * 4);
    blink.visible = cover.opacity > 0;
    blink.position.copy(camera.position);
    if (latest.current.comfort.turns)
      for (const source of gl.xr.getSession()?.inputSources ?? []) {
        if (source.handedness === 'left') continue;
        const way = stick.current.read(source.gamepad?.axes[2] ?? source.gamepad?.axes[0] ?? 0);
        if (way) {
          spot.current = turned(spot.current, -way * TURN, camera.position);
          cover.opacity = 1;
        }
      }
    rig.position.set(spot.current.x, height, spot.current.z);
    rig.rotation.y = spot.current.turn;
    // A softer picture is far more comfortable than a slow one.
    const sharp = pace.current.frame(dt);
    const space = gl.xr.getReferenceSpace();
    const pose = sharp < 1 && space ? gl.xr.getFrame().getViewerPose(space) : null;
    for (const v of pose?.views ?? [])
      (v as XRView & { requestViewportScale?: (n: number) => void }).requestViewportScale?.(sharp);
  });
  return null;
}

export default function F195({ data, finish }: ActivityProps) {
  const d = data as Record<
    | 'scene'
    | 'pick'
    | 'enter'
    | 'none'
    | 'hopon'
    | 'hopnote'
    | 'turnl'
    | 'turnr'
    | 'forward'
    | 'back'
    | 'age'
    | 'same'
    | 'comfort'
    | 'turnon'
    | 'turnnote'
    | 'hopsize'
    | 'short'
    | 'long'
    | 'fail',
    Text
  > & { ages: Note[]; notes: Note[] };
  const p = useProfile()!;
  const places = SITES.filter((s) => VIEWS[s.id] && isOpen(p, s));
  const [id, setId] = useState(places[0].id);
  const v = VIEWS[id];
  const place = places.find((s) => s.id === id)!;
  const [can, setCan] = useState<boolean | null>(null);
  const [comfort, setComfort] = useState(() => Comfort.catch(STILL).parse(p.made.F195));
  const change = (c: Partial<Comfort>) => {
    const next = { ...comfort, ...c };
    setComfort(next);
    saveMade('F195', next);
  };
  const [after, setAfter] = useState<'same' | 'fail' | null>(null);
  const quality = useGame((s) => s.settings.quality);
  const pace = useRef(new Pace());
  const spot = useRef<Spot>({ x: v.at[0], z: v.at[1], turn: 0 });
  const clock = useRef(newClock(100000));
  const [gl, setGl] = useState<THREE.WebGLRenderer | null>(null);
  const land = place.terrain;
  const height = seabed(land, v.at[0], v.at[1]) + v.up;
  useEffect(() => {
    const x = xr();
    void (x ? x.isSessionSupported('immersive-vr') : Promise.resolve(false)).then(setCan, () =>
      setCan(false),
    );
  }, []);
  /** Movement is one short hop at a time, never a glide, and never into the seabed. */
  const move = (x: number, z: number) => {
    const s = spot.current;
    const nx = Math.max(v.at[0] - 14, Math.min(v.at[0] + 14, s.x + x));
    const nz = Math.max(v.at[1] - 14, Math.min(v.at[1] + 14, s.z + z));
    if (seabed(land, nx, nz) >= height - 0.8) return false;
    spot.current = { ...s, x: nx, z: nz };
    return true;
  };
  const step = (k: number) => move(-Math.sin(spot.current.turn) * k, -Math.cos(spot.current.turn) * k);
  const enter = async () => {
    const x = xr();
    if (!x || !gl) return;
    setAfter(null);
    try {
      const session = await x.requestSession('immersive-vr', { optionalFeatures: ['local-floor'] });
      gl.xr.enabled = true;
      gl.xr.setReferenceSpaceType('local');
      gl.xr.setFramebufferScaleFactor(SHARPNESS[quality === 'auto' ? guess() : quality]);
      session.addEventListener('end', () => {
        gl.xr.enabled = false;
        setAfter('same');
      });
      await gl.xr.setSession(session);
      // The edges of the view, which the eye hardly sees, are drawn with less detail.
      gl.xr.setFoveation(1);
      const rate = chooseRate(session.supportedFrameRates);
      pace.current = new Pace(rate);
      await session.updateTargetFrameRate?.(rate).catch(() => undefined);
      finish();
    } catch {
      gl.xr.enabled = false;
      setAfter('fail');
    }
  };
  return (
    <div>
      <p className="note">
        <Say text={d.age} />
      </p>
      <Facts notes={d.ages} />
      <Choice
        label={say(d.pick)}
        value={id}
        set={(n) => {
          spot.current = { x: VIEWS[n].at[0], z: VIEWS[n].at[1], turn: 0 };
          setId(n);
        }}
        options={places.map((s) => ({ value: s.id, label: s.name }))}
      />
      <Stage
        key={id}
        className="wide"
        clock={clock}
        label={`${say(d.scene)}. ${place.name}`}
        site={id}
        land={{ half: land.half }}
        few={0.6}
        surface
        turn={3}
        water={{ depth: 8 }}
        view={() => {
          const s = spot.current;
          return {
            at: [s.x, height, s.z],
            look: [s.x - Math.sin(s.turn) * 5, height, s.z - Math.cos(s.turn) * 5],
          };
        }}
      >
        <Headset spot={spot} height={height} comfort={comfort} pace={pace} ready={setGl} hop={move} />
        {v.cast.map((c, n) => (
          <Cast
            key={c.id}
            id={c.id}
            count={c.n}
            move={(i, k) => {
              if (pace.current.fewer && i >= 6 && i % 2) return { x: 0, y: 0, z: 0, hide: true };
              const a = k.s * (0.09 + n * 0.02) * (n % 2 ? -1 : 1) + (i / c.n) * (c.n > 8 ? 2.4 : 6.28) + n;
              const r = c.far + (i % 5) * 0.5;
              const x = v.at[0] + Math.cos(a) * r;
              const z = v.at[1] - 3 + Math.sin(a) * r;
              return {
                x,
                z,
                y: Math.min(-0.8, Math.max(seabed(land, x, z) + 0.6, height - v.up + c.up + (i % 4) * 0.3)),
              };
            }}
          />
        ))}
      </Stage>
      <div className="row wrap">
        <Button onClick={() => (spot.current = { ...spot.current, turn: spot.current.turn + Math.PI / 6 })}>
          {say(d.turnl)}
        </Button>
        <Button onClick={() => step(2)}>{say(d.forward)}</Button>
        <Button onClick={() => step(-2)}>{say(d.back)}</Button>
        <Button onClick={() => (spot.current = { ...spot.current, turn: spot.current.turn - Math.PI / 6 })}>
          {say(d.turnr)}
        </Button>
      </div>
      <h3>{say(d.comfort)}</h3>
      <Toggle label={say(d.hopon)} note={say(d.hopnote)} on={comfort.hops} set={(hops) => change({ hops })} />
      {comfort.hops && (
        <Choice
          label={say(d.hopsize)}
          value={comfort.far}
          set={(far) => change({ far })}
          options={[
            { value: 1, label: say(d.short) },
            { value: 2, label: say(d.long) },
          ]}
        />
      )}
      <Toggle
        label={say(d.turnon)}
        note={say(d.turnnote)}
        on={comfort.turns}
        set={(turns) => change({ turns })}
      />
      {can === false ? (
        <p className="note">
          <Say text={d.none} />
        </p>
      ) : (
        <Button kind="main" disabled={!can || !gl} onClick={() => void enter()}>
          {say(d.enter)}
        </Button>
      )}
      {after === 'same' && (
        <Good>
          <Say text={d.same} />
        </Good>
      )}
      {after === 'fail' && (
        <p role="alert">
          <Say text={d.fail} />
        </p>
      )}
      <h3>{t('whatWeKnow')}</h3>
      <Facts notes={d.notes} />
    </div>
  );
}
