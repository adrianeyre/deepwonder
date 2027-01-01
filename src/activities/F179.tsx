// A canvas has no other tag that a screen reader would call a picture.
/* oxlint-disable jsx-a11y/prefer-tag-over-role */
import { useEffect, useRef, useState } from 'react';
import { bus, context } from '../audio/sound';
import { say } from '../content';
import { GrownupGate } from '../ui/More';
import { soundOf } from './b-shared';
import {
  Button,
  Call,
  Choice,
  Fact,
  Good,
  ReadButton,
  Say,
  Slider,
  type ActivityProps,
  type Note,
  type Text,
} from './kit';

type Data = Record<
  | 'how'
  | 'choose'
  | 'whale'
  | 'you'
  | 'play'
  | 'mic'
  | 'ask'
  | 'grown'
  | 'allow'
  | 'off'
  | 'on'
  | 'blocked'
  | 'yours'
  | 'draw'
  | 'drawHow'
  | 'note'
  | 'playMine'
  | 'copy'
  | 'mine'
  | 'low'
  | 'mid'
  | 'high'
  | 'tip',
  Text
> & { singers: { file: string; shape: number[] }[]; fact: Note };
const pitch = (v: number) => 160 * 2 ** (v / 3.2);
const [W, H] = [480, 150];

/** Draws the sound from the microphone as it comes in. Nothing is recorded, played back or sent. */
function Mic({ d, finish }: { d: Data; finish: () => void }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const [state, setState] = useState<'off' | 'on' | 'blocked'>('off');
  const stream = useRef<MediaStream | null>(null);
  const node = useRef<MediaStreamAudioSourceNode | null>(null);
  const frame = useRef(0);
  const gone = useRef(false);
  const close = () => {
    cancelAnimationFrame(frame.current);
    node.current?.disconnect();
    for (const x of stream.current?.getTracks() ?? []) x.stop();
    stream.current = null;
  };
  useEffect(() => {
    gone.current = false;
    return () => {
      gone.current = true;
      close();
    };
  }, []);
  const start = async () => {
    const c = context();
    try {
      if (!c) throw new Error('no sound');
      const s = await navigator.mediaDevices.getUserMedia({ audio: true });
      if (gone.current) {
        for (const x of s.getTracks()) x.stop();
        return;
      }
      stream.current = s;
      const a = c.createAnalyser();
      a.fftSize = 2048;
      a.smoothingTimeConstant = 0.3;
      node.current = c.createMediaStreamSource(s);
      node.current.connect(a);
      setState('on');
      finish();
      const bins = new Uint8Array(a.frequencyBinCount);
      let last = 0;
      const draw = (now: number) => {
        frame.current = requestAnimationFrame(draw);
        const g = canvas.current?.getContext('2d');
        if (!g || now - last < 33) return;
        last = now;
        a.getByteFrequencyData(bins);
        g.drawImage(g.canvas, -2, 0);
        for (let y = 0; y < H; y++) {
          const f = 80 * 2 ** ((1 - y / H) * 5);
          const v = bins[Math.round((f / c.sampleRate) * a.fftSize)] / 255;
          g.fillStyle = `hsl(${195 - v * 150} 80% ${10 + v * 68}%)`;
          g.fillRect(W - 2, y, 2, 1);
        }
      };
      frame.current = requestAnimationFrame(draw);
    } catch {
      if (!gone.current) setState('blocked');
    }
  };
  return (
    <>
      {state === 'on' ? (
        <>
          <p aria-live="polite">
            <b>
              ● <Say text={d.on} />
            </b>{' '}
            <Say text={d.yours} />
          </p>
          <Button
            kind="main"
            onClick={() => {
              close();
              setState('off');
            }}
          >
            <Say text={d.off} />
          </Button>
        </>
      ) : (
        <Button kind="main" onClick={() => void start()}>
          <Say text={d.allow} />
        </Button>
      )}
      <canvas
        ref={canvas}
        width={W}
        height={H}
        role="img"
        aria-label={say(d.yours)}
        style={{ width: '100%', borderRadius: 12, background: '#062a38', display: 'block', marginTop: 8 }}
      />
      {state === 'blocked' && (
        <p className="note" aria-live="polite">
          <Say text={d.blocked} />
        </p>
      )}
    </>
  );
}
export default function F179({ data, finish }: ActivityProps) {
  const d = data as Data;
  const [who, setWho] = useState(0);
  const [mic, setMic] = useState(false);
  const [mine, setMine] = useState([3, 3, 4, 5, 5, 4, 3, 3]);
  const osc = useRef<OscillatorNode | null>(null);
  const s = d.singers[who];
  const sound = soundOf(s.file);
  const hush = () => {
    osc.current?.stop();
    osc.current = null;
  };
  useEffect(() => () => osc.current?.stop(), []);
  const sing = () => {
    hush();
    const c = context();
    if (!c) return;
    const o = c.createOscillator();
    const g = c.createGain();
    const f = c.createBiquadFilter();
    const t0 = c.currentTime + 0.05;
    o.type = 'triangle';
    f.type = 'lowpass';
    f.frequency.value = 1400;
    o.frequency.setValueAtTime(pitch(mine[0]), t0);
    mine.forEach((v, i) => o.frequency.exponentialRampToValueAtTime(pitch(v), t0 + 0.1 + i * 0.45));
    g.gain.setValueAtTime(0, t0);
    g.gain.linearRampToValueAtTime(0.22, t0 + 0.25);
    g.gain.setValueAtTime(0.22, t0 + 3);
    g.gain.linearRampToValueAtTime(0, t0 + 3.6);
    o.connect(f).connect(g).connect(bus('effects'));
    o.start(t0);
    o.stop(t0 + 3.7);
    o.onended = () => {
      if (osc.current === o) osc.current = null;
    };
    osc.current = o;
    finish();
  };
  const line = (v: number[]) => v.map((n, i) => `${30 + i * 60},${135 - n * 13}`).join(' ');
  const level = (v: number) => say(v < 3 ? d.low : v < 7 ? d.mid : d.high);
  return (
    <>
      <p>
        <Say text={d.how} /> <ReadButton small text={d.how} />
      </p>
      <Choice
        label={say(d.choose)}
        value={who}
        options={d.singers.map((x, i) => ({ value: i, label: say(soundOf(x.file).name) }))}
        set={setWho}
      />
      <div className="b-two">
        <div>
          <h3>
            <Say text={d.whale} />: <Say text={sound.name} />
          </h3>
          <Call key={s.file} file={s.file} label={say(d.play)} />
          <p>
            <Say text={sound.what} /> <Say text={d.tip} />
          </p>
        </div>
        <div>
          <h3>
            <Say text={d.you} />
          </h3>
          {mic ? (
            <GrownupGate>
              <p className="note">
                <Say text={d.grown} />
              </p>
              <Mic d={d} finish={finish} />
            </GrownupGate>
          ) : (
            <>
              <p>
                <Say text={d.ask} />
              </p>
              <Button onClick={() => setMic(true)}>
                <Say text={d.mic} />
              </Button>
            </>
          )}
        </div>
      </div>
      <h3>
        <Say text={d.draw} />
      </h3>
      <p>
        <Say text={d.drawHow} /> <ReadButton small text={d.drawHow} />
      </p>
      <div className="b-two">
        <div>
          <svg
            className="b-pic"
            viewBox="0 0 480 150"
            role="img"
            aria-label={`${say(d.mine)} ${mine.map(level).join(', ')}`}
            style={{ background: '#062a38' }}
          >
            {[0, 1, 2, 3].map((i) => (
              <line
                key={i}
                x1="0"
                x2="480"
                y1={18 + i * 39}
                y2={18 + i * 39}
                stroke="#5fc9e6"
                strokeOpacity="0.2"
              />
            ))}
            <polyline
              points={line(s.shape)}
              fill="none"
              stroke="#8fe0ee"
              strokeWidth="3"
              strokeDasharray="4 7"
            />
            <polyline
              points={line(mine)}
              fill="none"
              stroke="#ffd257"
              strokeWidth="7"
              strokeLinejoin="round"
              strokeLinecap="round"
            />
            {mine.map((v, i) => (
              <circle key={i} cx={30 + i * 60} cy={135 - v * 13} r="7" fill="#fff" />
            ))}
          </svg>
          <div className="row wrap">
            <Button kind="main" icon="play" onClick={sing}>
              <Say text={d.playMine} />
            </Button>
            <Button onClick={() => setMine(s.shape)}>
              <Say text={d.copy} />
            </Button>
          </div>
        </div>
        <div>
          {mine.map((v, i) => (
            <Slider
              key={i}
              label={`${say(d.note)} ${i + 1}`}
              value={v}
              min={0}
              max={9}
              step={1}
              set={(n) => setMine(mine.map((x, k) => (k === i ? n : x)))}
              show={level(v)}
            />
          ))}
        </div>
      </div>
      <Good>
        <Fact note={d.fact} />
      </Good>
    </>
  );
}
