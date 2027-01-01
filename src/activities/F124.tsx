import { useState } from 'react';
import skin from './a-dogfish-skin.jpg';
import { Bar, Found, Reply, along, noise, num, sea, tag, words, type Words } from './a-shared';
import { Button, Drawing, Facts, Predict, Slider, type ActivityProps, type Note } from './kit';

interface Data extends Words {
  /** Metres a second, and the drag of the shark skin against the smooth sheet in per cent, as measured. */
  data: number[][];
  limits: Note[];
  between: Note;
}
function Test({ d, picked, finish }: { d: Data; picked: number; finish: () => void }) {
  const w = words(d);
  const [speed, setSpeed] = useState(0.13);
  const [log, setLog] = useState<number[]>([]);
  const change = along(d.data, speed);
  const drag = 100 + change;
  const say = Math.abs(change) < 0.6 ? 'same' : change < 0 ? 'less' : 'more';
  const both = log.some((s) => along(d.data, s) < -0.6) && log.some((s) => along(d.data, s) > 0.6);
  return (
    <>
      <Reply d={d} picked={picked} />
      <Drawing
        label={w('pic', { n: num(drag) })}
        height={400}
        draw={(g, t, W, H) => {
          sea(g, 0, 0, W, H, '#bfe8ef', '#5fb4c7');
          [0, 1].forEach((k) => {
            const y = 100 + k * 200;
            const rough = k === 1;
            const wake = (rough ? drag : 100) / 100;
            // Lines of flow. They bend round the sheet, and the wake behind it is wider when the drag is greater.
            for (let i = -5; i <= 5; i++) {
              if (!i) continue;
              const off = i * 14;
              g.strokeStyle = 'rgba(255,255,255,.85)';
              g.lineWidth = 2;
              g.setLineDash([34, 20]);
              g.lineDashOffset = -t * speed * 420 + i * 13;
              g.beginPath();
              for (let x = 0; x <= W; x += 12) {
                const past = Math.max(0, (x - 520) / 200);
                const near = Math.exp(-(((x - 380) / 190) ** 2)) * 8 * Math.sign(i);
                const swirl =
                  Math.abs(i) < 3 && past
                    ? Math.sin(x * 0.055 - t * speed * 18 + i) * 9 * wake ** 3 * Math.min(1, past)
                    : 0;
                g.lineTo(x, y + off + near + swirl);
              }
              g.stroke();
            }
            g.setLineDash([]);
            const f = g.createLinearGradient(0, y - 9, 0, y + 9);
            f.addColorStop(0, rough ? '#8d9ba2' : '#f7f1df');
            f.addColorStop(1, rough ? '#4c5b63' : '#c5b78f');
            g.fillStyle = f;
            g.beginPath();
            g.roundRect(230, y - 8, 300, 16, 8);
            g.fill();
            if (rough)
              for (let i = 0; i < 36; i++)
                for (const s of [-1, 1]) {
                  const x = 236 + i * 8;
                  g.fillStyle = noise(i) > 0.5 ? '#5e6e76' : '#74858d';
                  g.beginPath();
                  g.moveTo(x, y + s * 7);
                  g.quadraticCurveTo(x + 4, y + s * 15, x + 12, y + s * 13);
                  g.lineTo(x + 8, y + s * 7);
                  g.fill();
                }
            g.fillStyle = '#26363d';
            g.fillRect(224, y - 34, 7, 68);
            // A spring balance, stretched by the drag.
            const pull = 40 + (rough ? drag : 100) * 0.7;
            g.strokeStyle = '#26363d';
            g.lineWidth = 3;
            g.beginPath();
            for (let i = 0; i <= 24; i++)
              g.lineTo(224 - (i / 24) * pull, y + (i % 2 ? 8 : -8) * (i && i < 24 ? 1 : 0));
            g.stroke();
            g.fillRect(224 - pull - 6, y - 14, 6, 28);
            tag(g, w(rough ? 'rough' : 'smooth'), 380, y - 74);
            tag(g, num(rough ? drag : 100), 60, y - 40, { size: 24 });
          });
        }}
      />
      <Slider
        label={w('speed')}
        min={0.13}
        max={0.58}
        step={0.01}
        value={speed}
        set={setSpeed}
        show={w('ms', { n: num(speed, 2) })}
      />
      <Bar label={w('smooth')} value={100} of={125} text="100" colour="#8a7337" />
      <Bar label={w('rough')} value={drag} of={125} text={num(drag, 1)} colour="#4c5b63" />
      <p className="note" aria-live="polite">
        {w(say, { n: num(Math.abs(change), 1) })}
      </p>
      <Button
        onClick={() => {
          if (log.includes(speed)) return;
          const now = [...log, speed].sort((a, b) => a - b);
          setLog(now);
          if (!both && now.some((s) => along(d.data, s) < -0.6) && now.some((s) => along(d.data, s) > 0.6))
            finish();
        }}
      >
        {w('log')}
      </Button>
      {log.length > 0 && (
        <table className="a-table">
          <caption>
            {w('table')}. {w('drag')}
          </caption>
          <thead>
            <tr>
              <th>{w('col')}</th>
              <th>{w('smooth')}</th>
              <th>{w('rough')}</th>
            </tr>
          </thead>
          <tbody>
            {log.map((s) => (
              <tr key={s}>
                <th>{w('ms', { n: num(s, 2) })}</th>
                <td>100</td>
                <td>{num(100 + along(d.data, s), 1)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {both && <Found notes={[...d.facts, d.between]} />}
    </>
  );
}

export default function F124({ data, finish }: ActivityProps) {
  const d = data as Data;
  const w = words(d);
  return (
    <>
      <Predict ask={d.predict!.ask} options={d.predict!.options}>
        {(n) => <Test d={d} picked={n} finish={finish} />}
      </Predict>
      <h3>{w('close')}</h3>
      <figure style={{ margin: 0, maxWidth: 640 }}>
        <img
          src={skin}
          alt={w('photo')}
          width={1000}
          height={836}
          style={{ width: '100%', height: 'auto', borderRadius: 16 }}
        />
        <figcaption className="a-small">{w('credit')}</figcaption>
      </figure>
      <h3>{w('limits')}</h3>
      <Facts notes={d.limits} />
    </>
  );
}
