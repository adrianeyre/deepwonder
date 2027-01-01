import { useMemo, useRef, useState } from 'react';
import map from '../../content/map.json';
import { say } from '../content';
import { Found, Lead, Readings, arrow, clamp, num, step, tag, words, type Words } from './a-shared';
import { Button, Choice, Drawing, Facts, Toggle, type ActivityProps, type Note, type Text } from './kit';

interface Data extends Words {
  lead: Text;
  days: number;
  places: { id: string; name: Text; lon: number; lat: number; flag: [number, number] }[];
  win: Text;
  litter: Note;
  model: Note;
  /** Average surface currents in cm/s. Row 0 is the south. null is land, or no data. */
  data: {
    west: number;
    south: number;
    step: number;
    nx: number;
    ny: number;
    u: (number | null)[];
    v: (number | null)[];
  };
}
type Grid = Data['data'];
/** The current at a point, blended from the four cells around it. Nothing is made up where there is no data. */
function flow(d: Grid, lon: number, lat: number): [number, number] | null {
  const x = (lon - d.west) / d.step - 0.5;
  const y = (lat - d.south) / d.step - 0.5;
  const i = Math.floor(x);
  const j = Math.floor(y);
  let [u, v, sum] = [0, 0, 0];
  for (const [a, b] of [
    [0, 0],
    [1, 0],
    [0, 1],
    [1, 1],
  ]) {
    const [p, q] = [i + a, j + b];
    if (p < 0 || q < 0 || p >= d.nx || q >= d.ny) continue;
    const at = q * d.nx + p;
    const [cu, cv] = [d.u[at], d.v[at]];
    if (cu === null || cv === null) continue;
    const k = Math.abs(1 - a - (x - i)) * Math.abs(1 - b - (y - j));
    u += k * cu;
    v += k * cv;
    sum += k;
  }
  return sum < 0.3 ? null : [u / sum, v / sum];
}
const KM = 111.2;
const RAD = Math.PI / 180;
/** Follows the water for a number of days, one day at a time, by the midpoint rule. */
function drift(d: Grid, lon: number, lat: number, days: number) {
  const path: [number, number][] = [[lon, lat]];
  const day = (f: [number, number], at: number, part: number): [number, number] => {
    // 1 cm/s is 0.864 km in a day.
    const k = (0.864 * part) / KM;
    return [(f[0] * k) / Math.cos(at * RAD), f[1] * k];
  };
  for (let n = 0; n < days; n++) {
    const a = flow(d, lon, lat);
    if (!a) return { path, ashore: true };
    const h = day(a, lat, 0.5);
    const b = flow(d, lon + h[0], lat + h[1]);
    if (!b) return { path, ashore: true };
    const s = day(b, lat + h[1], 1);
    lon += s[0];
    lat += s[1];
    path.push([lon, lat]);
  }
  return { path, ashore: false };
}
/** Distance over the round Earth, in kilometres. */
function apart(a: [number, number], b: [number, number]) {
  const s =
    Math.sin(((b[1] - a[1]) * RAD) / 2) ** 2 +
    Math.cos(a[1] * RAD) * Math.cos(b[1] * RAD) * Math.sin(((b[0] - a[0]) * RAD) / 2) ** 2;
  return 2 * 6371 * Math.asin(Math.sqrt(s));
}
const K = 7.6;
const TOP = 65;
const WEST = -100;
const X = (lon: number) => (lon - WEST) * K;
const Y = (lat: number) => (TOP - lat) * K;

export default function F133({ data, finish }: ActivityProps) {
  const d = data as Data;
  const w = words(d);
  const land = useMemo(() => new Path2D(map.path), []);
  const [id, setId] = useState(d.places[0].id);
  const p = d.places.find((q) => q.id === id)!;
  const [flag, setFlag] = useState<[number, number]>(p.flag);
  const [going, setGoing] = useState(false);
  const [over, setOver] = useState(false);
  const [arrows, setArrows] = useState(false);
  const [log, setLog] = useState<Record<string, { days: number; km: number; apart: number }>>({});
  const clock = useRef({ t: 0, day: 0 });
  const trip = useMemo(() => drift(d.data, p.lon, p.lat, d.days), [d, p]);
  const end = trip.path[trip.path.length - 1];
  const days = trip.path.length - 1;
  const long = trip.path.reduce((n, q, i) => n + (i ? apart(trip.path[i - 1], q) : 0), 0);
  const miss = apart(flag, end);
  const place = (q: [number, number]) => ({
    ew: w(q[0] > 0 ? 'degE' : 'degW', { n: num(Math.abs(q[0])) }),
    ns: w('degN', { n: num(q[1]) }),
  });
  const put = (lon: number, lat: number) => {
    if (!going) setFlag([clamp(lon, -99, 10), clamp(lat, 5, 64)]);
  };
  const start = (to: string) => {
    setId(to);
    setFlag(d.places.find((q) => q.id === to)!.flag);
    setGoing(false);
    setOver(false);
    clock.current.day = 0;
  };
  return (
    <>
      <Lead text={d.lead} />
      <Choice
        label={w('where')}
        value={id}
        set={start}
        options={d.places.map((q) => ({ value: q.id, label: say(q.name) }))}
      />
      <h3>{w('guessH')}</h3>
      <p>{w('guess', { n: d.days })}</p>
      <Drawing
        label={
          over
            ? w('picDone', { place: say(p.name), ...place(end) })
            : w('pic', { place: say(p.name), ...place(flag) })
        }
        width={840}
        height={460}
        onPoint={(x, y, phase) => phase !== 'up' && put(x / K + WEST, TOP - y / K)}
        draw={(g, t, W, H) => {
          const c = clock.current;
          const dt = step(c, t);
          if (going && !over) {
            c.day = Math.min(days, c.day + dt * 90);
            if (c.day >= days) {
              setOver(true);
              setLog((l) => ({ ...l, [id]: { days, km: long, apart: miss } }));
              finish();
            }
          }
          g.fillStyle = '#1b7a93';
          g.fillRect(0, 0, W, H);
          if (arrows)
            for (let lat = 6; lat < 64; lat += 2.5)
              for (let lon = -98; lon < 10; lon += 2.5) {
                const f = flow(d.data, lon, lat);
                if (!f) continue;
                const v = Math.hypot(...f);
                const l = clamp(5 + v * 0.55, 5, 26) / Math.max(v, 0.01);
                arrow(
                  g,
                  X(lon),
                  Y(lat),
                  f[0] * l,
                  -f[1] * l,
                  v > 20 ? '#ffd672' : 'rgba(251,246,234,.75)',
                  v > 20 ? 3 : 1.6,
                );
              }
          g.save();
          // The map is 360 by 180, with longitude 0 at x = 180.
          g.translate(-(WEST + 180) * K, -(90 - TOP) * K);
          g.scale(K, K);
          g.fillStyle = '#e3cf9d';
          g.fill(land);
          g.strokeStyle = '#6e5a2c';
          g.lineWidth = 0.18;
          g.stroke(land);
          g.restore();
          const upto = Math.floor(c.day);
          if (going) {
            g.strokeStyle = '#fbf6ea';
            g.lineWidth = 3.5;
            g.setLineDash([]);
            g.beginPath();
            for (let i = 0; i <= upto; i++) g.lineTo(X(trip.path[i][0]), Y(trip.path[i][1]));
            g.stroke();
            if (over) {
              g.setLineDash([4, 7]);
              g.lineWidth = 2.5;
              g.beginPath();
              g.moveTo(X(flag[0]), Y(flag[1]));
              g.lineTo(X(end[0]), Y(end[1]));
              g.stroke();
              g.setLineDash([]);
            }
          }
          g.strokeStyle = '#fbf6ea';
          g.lineWidth = 3;
          g.beginPath();
          g.arc(X(p.lon), Y(p.lat), 9, 0, 7);
          g.stroke();
          tag(g, w('start'), X(p.lon), Y(p.lat) + 26, { size: 14 });
          // The flag marks the prediction.
          const [fx, fy] = [X(flag[0]), Y(flag[1])];
          g.strokeStyle = '#0c2b38';
          g.lineWidth = 3;
          g.beginPath();
          g.moveTo(fx, fy);
          g.lineTo(fx, fy - 36);
          g.stroke();
          g.fillStyle = '#f2b632';
          g.beginPath();
          g.moveTo(fx, fy - 36);
          g.lineTo(fx + 26, fy - 28 + Math.sin(t * 2) * 2);
          g.lineTo(fx, fy - 18);
          g.fill();
          g.stroke();
          tag(g, w('you'), clamp(fx, 60, W - 60), fy + 14, { size: 14 });
          // The float: a ball with a small mast.
          const [x, y] = trip.path[Math.min(upto, days)];
          g.fillStyle = '#c8321e';
          g.strokeStyle = '#fff';
          g.lineWidth = 2.5;
          g.beginPath();
          g.arc(X(x), Y(y), 8, 0, 7);
          g.fill();
          g.stroke();
          if (going) {
            tag(g, w('float'), clamp(X(x), 50, W - 50), Y(y) - 24, { size: 14 });
            tag(g, `${w('day')}: ${upto}`, W - 14, H - 22, { size: 18, align: 'right' });
          }
        }}
      />
      <div className="row wrap">
        {(
          [
            ['west', -3, 0],
            ['east', 3, 0],
            ['north', 0, 3],
            ['south', 0, -3],
          ] as const
        ).map(([k, x, y]) => (
          <Button key={k} disabled={going} onClick={() => put(flag[0] + x, flag[1] + y)}>
            {w(k)}
          </Button>
        ))}
        {!going && (
          <Button kind="main" icon="tick" onClick={() => setGoing(true)}>
            {w('go')}
          </Button>
        )}
      </div>
      <Toggle label={w('currents')} note={w('currentsNote')} on={arrows} set={setArrows} />
      <div aria-live="polite">
        {over && (
          <div className="note good">
            <p>
              <b>{w(miss < 700 ? 'near' : miss < 2000 ? 'mid' : 'off')}</b>{' '}
              {w(trip.ashore ? 'ashore' : 'sea', { n: days })}
            </p>
            <Readings
              list={[
                [w('far'), w('km', { n: num(Math.round(long / 10) * 10) })],
                [w('apart'), w('km', { n: num(Math.round(miss / 10) * 10) })],
                [w('ended'), `${place(end).ns}, ${place(end).ew}`],
              ]}
            />
            <Button
              icon="again"
              onClick={() =>
                start(
                  (d.places.find((q) => q.id !== id && !log[q.id]) ?? d.places.find((q) => q.id !== id)!).id,
                )
              }
            >
              {w('again')}
            </Button>
          </div>
        )}
      </div>
      {Object.keys(log).length > 0 && (
        <>
          <div className="a-scroll">
            <table className="a-table">
              <caption>{w('results')}</caption>
              <thead>
                <tr>
                  <th scope="col">{w('place')}</th>
                  <th scope="col">{w('days')}</th>
                  <th scope="col">{w('far')}</th>
                  <th scope="col">{w('apart')}</th>
                </tr>
              </thead>
              <tbody>
                {d.places
                  .filter((q) => log[q.id])
                  .map((q) => (
                    <tr key={q.id}>
                      <th scope="row">{say(q.name)}</th>
                      <td>{log[q.id].days}</td>
                      <td>{w('km', { n: num(log[q.id].km) })}</td>
                      <td>{w('km', { n: num(log[q.id].apart) })}</td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
          <Found text={d.win} />
        </>
      )}
      <Facts notes={[...d.facts, d.litter, d.model]} />
    </>
  );
}
