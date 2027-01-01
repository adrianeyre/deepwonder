import { useEffect, useMemo, useRef, useState } from 'react';
import { addPhoto } from '../game/photos';
import { useProfile } from '../game/store';
import { sunlightAt } from '../sim/depth';
import { Button, Drawing, Facts, Slider, thumb, type ActivityProps, type Note } from './kit';
import { KeyArea, PicturePicker, tag, uid, usePictures, words, type Picture, type Ui } from './D-shared';

interface Data {
  ui: Ui;
  facts: Note[];
}
const MOST = 7;
const PRACTICE = 15;
type Edit = { strength: number; bright: number; warm: number };
const NONE: Edit = { strength: 0, bright: 100, warm: 0 };

/** Divides each colour by the share of its light that is left, then brings the whole picture back to a fair brightness. */
function restore(from: ImageData, depth: number, e: Edit) {
  const left = sunlightAt(depth);
  const k = e.strength / 100;
  const gain = left.map(
    (v, i) => Math.min(MOST, (left[2] / v) ** k) * (i === 0 ? 1 + e.warm / 100 : 1) * (e.bright / 100),
  );
  const to = new ImageData(from.width, from.height);
  const table = gain.map((g) => {
    const t = new Uint8ClampedArray(256);
    // Bright places are eased towards white, so that a strong gain does not cut them off.
    for (let i = 0; i < 256; i++) {
      const v = (i / 255) * g;
      t[i] = 255 * (v < 0.7 ? v : 0.7 + 0.3 * (1 - Math.exp(-(v - 0.7) / 0.3)));
    }
    return t;
  });
  const [a, b] = [from.data, to.data];
  const plain = e.strength === 0 && e.warm === 0 && e.bright === 100;
  for (let i = 0; i < a.length; i += 4) {
    b[i] = plain ? a[i] : table[0][a[i]];
    b[i + 1] = plain ? a[i + 1] : table[1][a[i + 1]];
    b[i + 2] = plain ? a[i + 2] : table[2][a[i + 2]];
    b[i + 3] = 255;
  }
  return to;
}
const canvasOf = (w: number, h: number) => {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  return c;
};
const load = (src: string) =>
  new Promise<HTMLImageElement>((ok, no) => {
    const i = new Image();
    i.onload = () => ok(i);
    i.onerror = no;
    i.src = src;
  });
/** A clownfish on sand, then dimmed in the way that sunlight fades with depth. */
async function practice() {
  const c = canvasOf(800, 500);
  const g = c.getContext('2d')!;
  const sea = g.createLinearGradient(0, 0, 0, 500);
  sea.addColorStop(0, '#d8f4fb');
  sea.addColorStop(0.7, '#7fc6da');
  sea.addColorStop(0.72, '#ecd7a2');
  sea.addColorStop(1, '#c9a767');
  g.fillStyle = sea;
  g.fillRect(0, 0, 800, 500);
  for (let i = 0; i < 26; i++) {
    g.fillStyle = ['#e2574c', '#f2a03d', '#d9568f', '#ffcf5a'][i % 4];
    g.beginPath();
    g.ellipse((i * 137) % 800, 415 + ((i * 53) % 90), 30 + ((i * 17) % 30), 20 + ((i * 11) % 18), 0, 0, 7);
    g.fill();
  }
  g.drawImage(await load(thumb('clownfish')), 180, 70, 440, 330);
  const d = g.getImageData(0, 0, 800, 500);
  const left = sunlightAt(PRACTICE);
  for (let i = 0; i < d.data.length; i += 4) for (let k = 0; k < 3; k++) d.data[i + k] *= left[k];
  g.putImageData(d, 0, 0);
  return c.toDataURL('image/png');
}
export default function F174({ data, finish }: ActivityProps) {
  const d = data as Data;
  const w = words(d.ui);
  const owner = useProfile()?.id ?? '';
  const photos = usePictures(false);
  const [test, setTest] = useState<string | null>(null);
  const [pick, setPick] = useState<string | null>(null);
  const [source, setSource] = useState<{ key: string; data: ImageData } | null>(null);
  const [edit, setEdit] = useState<Edit>(NONE);
  const [wipe, setWipe] = useState(50);
  const [note, setNote] = useState<'saved' | 'full' | null>(null);
  useEffect(() => {
    void practice().then(setTest);
  }, []);
  const list: Picture[] = useMemo(
    () => [...(photos ?? []), ...(test ? [{ key: 'practice', src: test, name: w('practice') }] : [])],
    // The words do not change while this is open.
    // oxlint-disable-next-line react/exhaustive-deps
    [photos, test],
  );
  const now = list.find((p) => p.key === pick) ?? list[0];
  const depth = now?.photo?.depth ?? PRACTICE;
  useEffect(() => {
    if (!now) return;
    let live = true;
    void load(now.src).then((i) => {
      if (!live) return;
      const k = Math.min(1, 1400 / i.naturalWidth);
      const c = canvasOf(Math.round(i.naturalWidth * k), Math.round(i.naturalHeight * k));
      const g = c.getContext('2d', { willReadFrequently: true })!;
      g.drawImage(i, 0, 0, c.width, c.height);
      setSource({ key: now.key, data: g.getImageData(0, 0, c.width, c.height) });
    });
    return () => {
      live = false;
    };
  }, [now]);
  const [before, after] = useMemo(() => {
    if (!source) return [null, null];
    return [source.data, restore(source.data, depth, edit)].map((x) => {
      const c = canvasOf(x.width, x.height);
      c.getContext('2d')!.putImageData(x, 0, 0);
      return c;
    });
  }, [source, depth, edit]);
  const line = useRef(false);
  if (!photos || !source || !now) return null;
  const [W, H] = [760, Math.round((760 * source.data.height) / source.data.width)];
  const left = sunlightAt(depth).map((v) => Math.max(v > 0.001 ? 1 : 0, Math.round(v * 100)));
  const m = Math.round(depth);
  const set = (x: Partial<Edit>) => {
    setEdit({ ...edit, ...x });
    setNote(null);
  };
  const move = (v: number) => setWipe(Math.max(0, Math.min(100, Math.round(v))));
  const label = w('canvas', { d: m, n: wipe });
  return (
    <div>
      {photos.length === 0 && <p className="note">{w('practiceNote')}</p>}
      {list.length > 1 && (
        <PicturePicker
          label={w('pick')}
          list={list}
          value={now.key}
          set={(k) => {
            setPick(k);
            setEdit(NONE);
            setNote(null);
          }}
        />
      )}
      <KeyArea label={label} move={(dx, _, big) => move(wipe + dx * (big ? 10 : 2))}>
        <Drawing
          width={W}
          height={H}
          label={label}
          onPoint={(x, _, ph) => {
            line.current = ph === 'down' || (line.current && ph !== 'up');
            if (line.current) move((x / W) * 100);
          }}
          draw={(g) => {
            const x = (wipe / 100) * W;
            if (before) g.drawImage(before, 0, 0, W, H);
            g.save();
            g.beginPath();
            g.rect(0, 0, x, H);
            g.clip();
            if (after) g.drawImage(after, 0, 0, W, H);
            g.restore();
            g.fillStyle = '#062a38';
            g.fillRect(x - 3, 0, 6, H);
            g.fillStyle = '#fff';
            g.fillRect(x - 1, 0, 2, H);
            g.beginPath();
            g.arc(x, H / 2, 17, 0, 7);
            g.fill();
            g.strokeStyle = '#062a38';
            g.lineWidth = 3;
            g.stroke();
            g.beginPath();
            for (const s of [-1, 1]) {
              g.moveTo(x + s * 4, H / 2 - 5);
              g.lineTo(x + s * 9, H / 2);
              g.lineTo(x + s * 4, H / 2 + 5);
            }
            g.stroke();
            if (wipe > 16) tag(g, w('after'), 14, 24, 15, 'left');
            if (wipe < 84) tag(g, w('before'), W - 14, 24, 15, 'right');
          }}
        />
      </KeyArea>
      <div className="grid">
        <div>
          <Slider
            label={w('wipe')}
            min={0}
            max={100}
            step={1}
            value={wipe}
            set={move}
            show={w('pct', { n: wipe })}
          />
          <Slider
            label={w('strength')}
            min={0}
            max={100}
            step={5}
            value={edit.strength}
            set={(v) => set({ strength: v })}
            show={w('pct', { n: edit.strength })}
          />
          <Slider
            label={w('bright')}
            min={50}
            max={200}
            step={5}
            value={edit.bright}
            set={(v) => set({ bright: v })}
            show={w('pct', { n: edit.bright })}
          />
          <Slider
            label={w('warm')}
            min={0}
            max={60}
            step={5}
            value={edit.warm}
            set={(v) => set({ warm: v })}
            show={w('pct', { n: edit.warm })}
          />
          <div className="row wrap">
            <Button
              kind="main"
              icon="camera"
              onClick={() => {
                set({
                  strength: 100,
                  bright: Math.round(Math.min(170, 100 / Math.exp(-depth * 0.011)) / 5) * 5,
                });
                finish();
              }}
            >
              {w('auto', { d: m })}
            </Button>
            <Button icon="again" onClick={() => set(NONE)}>
              {w('reset')}
            </Button>
            {now.photo && (
              <Button
                disabled={edit === NONE || !after}
                onClick={() => {
                  if (!after || !now.photo) return;
                  if (photos.length >= 60) {
                    setNote('full');
                    return;
                  }
                  void addPhoto(owner, {
                    ...now.photo,
                    id: uid(),
                    taken: Date.now(),
                    image: after.toDataURL('image/jpeg', 0.86),
                  }).then(
                    () => setNote('saved'),
                    () => setNote('full'),
                  );
                }}
              >
                {w('save')}
              </Button>
            )}
          </div>
          <p aria-live="polite">{note ? w(note) : w('keep')}</p>
        </div>
        <div>
          <h3 style={{ marginTop: 0 }}>{w('why')}</h3>
          <p>{w('left', { d: m })}</p>
          {(['red', 'green', 'blue'] as const).map((c, i) => (
            <div
              key={c}
              style={{
                display: 'grid',
                gridTemplateColumns: '4.5rem 1fr 3rem',
                gap: 8,
                alignItems: 'center',
                margin: '6px 0',
              }}
            >
              <b>{w(c)}</b>
              <span style={{ height: 18, background: '#dccfae', borderRadius: 9, overflow: 'hidden' }}>
                <span
                  style={{
                    display: 'block',
                    height: '100%',
                    width: `${left[i]}%`,
                    background: ['#c4321f', '#2c7a3f', '#1f5fa8'][i],
                  }}
                />
              </span>
              <span>{w('pct', { n: left[i] })}</span>
            </div>
          ))}
          <p>{w('explain', { d: m, r: left[0], b: left[2] })}</p>
          <p>{w('limit')}</p>
        </div>
      </div>
      <Facts notes={d.facts} />
    </div>
  );
}
