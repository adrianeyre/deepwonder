import { useMemo, useRef, useState } from 'react';
import { play } from '../audio/sound';
import { say } from '../content';
import { WORDS } from '../content/words';
import { useProfile } from '../game/store';
import { useSeed } from './b-shared';
import {
  Button,
  Choice,
  Good,
  Icon,
  Printable,
  ReadButton,
  Say,
  shuffled,
  type ActivityProps,
  type Text,
} from './kit';
import './b.css';

type Data = Record<
  | 'kind'
  | 'fresh'
  | 'yours'
  | 'starter'
  | 'searchHow'
  | 'crossHow'
  | 'grid'
  | 'find'
  | 'found'
  | 'no'
  | 'startAt'
  | 'show'
  | 'across'
  | 'down'
  | 'letters'
  | 'right'
  | 'hint'
  | 'done'
  | 'sheet'
  | 'nameLine'
  | 'rowWord'
  | 'colWord'
  | 'listen'
  | 'typeHow'
  | 'add',
  Text
> & { kinds: Text[]; words: { word: string; clue: Text }[] };
interface Word {
  word: string;
  clue: Text;
}
interface Placed extends Word {
  x: number;
  y: number;
  dx: number;
  dy: number;
}
const N = 11;
const ABC = 'ABCDEFGHIKLMNOPRSTUWY';
const cells = (p: Placed) => Array.from(p.word, (_, i) => (p.y + p.dy * i) * 100 + p.x + p.dx * i);
const dice = (seed: number) => {
  let s = seed || 1;
  return (n: number) => (s = (Math.imul(s, 48271) >>> 0) % 2147483647) % n;
};

function searchGrid(list: Word[], seed: number) {
  const roll = dice(seed);
  const grid = new Map<number, string>();
  const placed: Placed[] = [];
  for (const w of shuffled(list, seed).sort((a, b) => b.word.length - a.word.length)) {
    if (placed.length === 7) break;
    for (let go = 0; go < 200; go++) {
      const [dx, dy] = [
        [1, 0],
        [0, 1],
        [1, 1],
      ][roll(3)];
      const p = {
        ...w,
        dx,
        dy,
        x: roll(N - dx * (w.word.length - 1)),
        y: roll(N - dy * (w.word.length - 1)),
      };
      const c = cells(p);
      if (c.some((k, i) => grid.has(k) && grid.get(k) !== w.word[i])) continue;
      if (placed.some((q) => q.word.includes(w.word) || w.word.includes(q.word))) break;
      c.forEach((k, i) => grid.set(k, w.word[i]));
      placed.push(p);
      break;
    }
  }
  for (let y = 0; y < N; y++)
    for (let x = 0; x < N; x++) if (!grid.has(y * 100 + x)) grid.set(y * 100 + x, ABC[roll(ABC.length)]);
  return { placed: placed.sort((a, b) => a.word.localeCompare(b.word)), grid };
}
/** Builds a crossword one word at a time. Each new word must cross one that is already there. */
function crossGrid(list: Word[], seed: number) {
  let best: Placed[] = [];
  for (let tryNo = 0; tryNo < 24 && best.length < 7; tryNo++) {
    const words = shuffled(list, seed + tryNo * 97);
    const grid = new Map<number, string>();
    const out: Placed[] = [];
    const add = (p: Placed) => {
      cells(p).forEach((k, i) => grid.set(k, p.word[i]));
      out.push(p);
    };
    add({ ...words[0], x: 40, y: 40, dx: 1, dy: 0 });
    for (const w of [...words.slice(1), ...words.slice(1)]) {
      if (out.length === 7) break;
      if (out.some((o) => o.word === w.word)) continue;
      let spot: Placed | null = null;
      for (const o of out) {
        for (let i = 0; i < o.word.length && !spot; i++)
          for (let j = 0; j < w.word.length && !spot; j++) {
            if (o.word[i] !== w.word[j]) continue;
            const [dx, dy] = [o.dy, o.dx];
            const p = { ...w, dx, dy, x: o.x + o.dx * i - dx * j, y: o.y + o.dy * i - dy * j };
            const xs = [...out, p].flatMap((q) => [q.x, q.x + q.dx * (q.word.length - 1)]);
            const ys = [...out, p].flatMap((q) => [q.y, q.y + q.dy * (q.word.length - 1)]);
            if (Math.max(...xs) - Math.min(...xs) >= 12 || Math.max(...ys) - Math.min(...ys) >= 12) continue;
            const c = cells(p);
            const step = dy * 100 + dx;
            const side = dx * 100 + dy;
            if (grid.has(c[0] - step) || grid.has(c.at(-1)! + step)) continue;
            // A letter may only touch another word where the two words cross.
            if (
              c.every((k, n) =>
                grid.has(k) ? grid.get(k) === w.word[n] : !grid.has(k - side) && !grid.has(k + side),
              )
            )
              spot = p;
          }
        if (spot) break;
      }
      if (spot) add(spot);
    }
    if (out.length > best.length) best = out;
  }
  const x0 = Math.min(...best.map((p) => p.x));
  const y0 = Math.min(...best.map((p) => p.y));
  const placed = best.map((p) => ({ ...p, x: p.x - x0, y: p.y - y0 })).sort((a, b) => a.y - b.y || a.x - b.x);
  const starts = [...new Set(placed.map((p) => p.y * 100 + p.x))];
  const grid = new Map(placed.flatMap((p) => cells(p).map((k, i) => [k, p.word[i]] as const)));
  return {
    list: placed.map((p) => ({
      ...p,
      n: starts.indexOf(p.y * 100 + p.x) + 1,
      id: `${p.dx ? 'a' : 'd'}${starts.indexOf(p.y * 100 + p.x) + 1}`,
    })),
    grid,
    w: Math.max(...[...grid.keys()].map((k) => k % 100)) + 1,
    h: Math.max(...[...grid.keys()].map((k) => Math.floor(k / 100))) + 1,
  };
}
const move = (k: number, key: string) =>
  ({ ArrowUp: k - 100, ArrowDown: k + 100, ArrowLeft: k - 1, ArrowRight: k + 1 })[key];
const range = (n: number) => Array.from({ length: n }, (_, i) => i);

function Search({ d, list, seed, finish }: { d: Data; list: Word[]; seed: number; finish: () => void }) {
  const { placed, grid } = useMemo(() => searchGrid(list, seed), [list, seed]);
  const [found, setFound] = useState<string[]>([]);
  const [first, setFirst] = useState<number | null>(null);
  const [at, setAt] = useState(0);
  const [no, setNo] = useState(false);
  const [typed, setTyped] = useState('');
  const [shown, setShown] = useState<number | null>(null);
  const box = useRef<HTMLTableElement>(null);
  const lit = new Set(placed.filter((p) => found.includes(p.word)).flatMap(cells));
  const get = (p: Placed | undefined) => {
    setFirst(null);
    setShown(null);
    if (!p) {
      setNo(true);
      play('hint');
      return;
    }
    if (found.includes(p.word)) return;
    setNo(false);
    setFound([...found, p.word]);
    play(found.length + 1 === placed.length ? 'right' : 'collect');
    if (found.length + 1 === placed.length) finish();
  };
  const press = (k: number) => {
    setAt(k);
    setNo(false);
    if (first === null) setFirst(k);
    else if (first === k) setFirst(null);
    else
      get(
        placed.find((p) => {
          const c = cells(p);
          return (c[0] === first && c.at(-1) === k) || (c[0] === k && c.at(-1) === first);
        }),
      );
  };
  const done = found.length === placed.length;
  const table = (live: boolean) => (
    <table className="b-letters" ref={live ? box : undefined} aria-label={say(d.grid)}>
      <tbody>
        {range(N).map((y) => (
          <tr key={y}>
            {range(N).map((x) => {
              const k = y * 100 + x;
              if (!live)
                return (
                  <td
                    key={x}
                    style={{
                      border: '1px solid #777',
                      width: '9mm',
                      height: '9mm',
                      textAlign: 'center',
                      fontWeight: 700,
                    }}
                  >
                    {grid.get(k)}
                  </td>
                );
              return (
                <td key={x}>
                  <button
                    type="button"
                    data-k={k}
                    tabIndex={k === at ? 0 : -1}
                    className={first === k || shown === k ? 'pick' : lit.has(k) ? 'hit' : ''}
                    aria-pressed={first === k}
                    aria-label={`${grid.get(k)}, ${say(d.rowWord)} ${y + 1}, ${say(d.colWord)} ${x + 1}${lit.has(k) ? `, ${say(d.found)}` : ''}`}
                    onClick={() => press(k)}
                    onKeyDown={(e) => {
                      const to = move(k, e.key);
                      if (to === undefined) return;
                      e.preventDefault();
                      if (!grid.has(to)) return;
                      setAt(to);
                      box.current?.querySelector<HTMLElement>(`[data-k="${to}"]`)?.focus();
                    }}
                  >
                    {grid.get(k)}
                  </button>
                </td>
              );
            })}
          </tr>
        ))}
      </tbody>
    </table>
  );
  const words = (live: boolean) => (
    <>
      <h3>
        <Say text={d.find} />
      </h3>
      <ul>
        {placed.map((p) => (
          <li key={p.word}>
            <b style={live && found.includes(p.word) ? { textDecoration: 'line-through' } : undefined}>
              {p.word}
            </b>{' '}
            {live && found.includes(p.word) && (
              <>
                <Icon name="tick" size={18} /> <Say text={d.found} />
              </>
            )}
            <br />
            <small>
              <Say text={p.clue} />
            </small>
          </li>
        ))}
      </ul>
    </>
  );
  return (
    <>
      <p>
        <Say text={d.searchHow} /> <ReadButton small text={d.searchHow} />
      </p>
      <div className="b-two">
        <div className="b-scroll">{table(true)}</div>
        <div>
          <div aria-live="polite">
            {no && (
              <p className="note">
                <Say text={d.no} />
              </p>
            )}
            {first !== null && (
              <p>
                <Say text={d.startAt} />: <b>{grid.get(first)}</b>
              </p>
            )}
            {done && (
              <Good>
                <Say text={d.done} />
              </Good>
            )}
          </div>
          {words(true)}
          {!done && (
            <Button
              icon="star"
              onClick={() => {
                const p = placed.find((q) => !found.includes(q.word))!;
                setShown(p.y * 100 + p.x);
                setAt(p.y * 100 + p.x);
              }}
            >
              <Say text={d.show} />
            </Button>
          )}
          {shown !== null && (
            <p className="note" aria-live="polite">
              {placed.find((q) => !found.includes(q.word))?.word}: <Say text={d.rowWord} />{' '}
              {Math.floor(shown / 100) + 1}, <Say text={d.colWord} /> {(shown % 100) + 1}
            </p>
          )}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (typed.trim()) get(placed.find((p) => p.word === typed.trim().toUpperCase()));
              setTyped('');
            }}
          >
            <label htmlFor="b-typed">
              <Say text={d.typeHow} />
            </label>
            <div className="row">
              <input
                id="b-typed"
                autoComplete="off"
                value={typed}
                onChange={(e) => setTyped(e.target.value.slice(0, 14))}
              />
              <button className="btn" type="submit">
                <Say text={d.add} />
              </button>
            </div>
          </form>
          <details>
            <summary style={{ minHeight: 44, paddingTop: 10 }}>
              <Say text={d.listen} />
            </summary>
            <ol>
              {range(N).map((y) => (
                <li key={y}>
                  {range(N)
                    .map((x) => grid.get(y * 100 + x))
                    .join(' ')}
                </li>
              ))}
            </ol>
            <p>
              <Say text={d.down} />
            </p>
            <ol>
              {range(N).map((x) => (
                <li key={x}>
                  {range(N)
                    .map((y) => grid.get(y * 100 + x))
                    .join(' ')}
                </li>
              ))}
            </ol>
          </details>
        </div>
      </div>
      <Printable name={say(d.sheet)}>
        <h2>
          <Say text={d.sheet} />
        </h2>
        <p>
          <Say text={d.nameLine} />: ______________________
        </p>
        {table(false)}
        {words(false)}
      </Printable>
    </>
  );
}
function Cross({ d, list, seed, finish }: { d: Data; list: Word[]; seed: number; finish: () => void }) {
  const c = useMemo(() => crossGrid(list, seed), [list, seed]);
  const [got, setGot] = useState<Record<number, string>>({});
  const [now, setNow] = useState(c.list[0].id);
  const [ended, setEnded] = useState(false);
  const box = useRef<HTMLTableElement>(null);
  const clue = c.list.find((p) => p.id === now) ?? c.list[0];
  const mine = new Set(cells(clue));
  const right = (p: Placed, g = got) => cells(p).every((k, i) => g[k] === p.word[i]);
  const all = c.list.every((p) => right(p));
  const write = (next: Record<number, string>) => {
    const fresh = c.list.some((p) => right(p, next) && !right(p));
    setGot(next);
    if (fresh) play('collect');
    if (!ended && c.list.every((p) => right(p, next))) {
      setEnded(true);
      play('right');
      finish();
    }
  };
  const focus = (k: number) => box.current?.querySelector<HTMLElement>(`[data-k="${k}"]`)?.focus();
  const table = (live: boolean) => (
    <table className="b-letters" ref={live ? box : undefined} aria-label={say(d.grid)}>
      <tbody>
        {range(c.h).map((y) => (
          <tr key={y}>
            {range(c.w).map((x) => {
              const k = y * 100 + x;
              const n = c.list.find((p) => p.y === y && p.x === x)?.n;
              if (!c.grid.has(k)) return <td key={x} aria-hidden="true" />;
              if (!live)
                return (
                  <td
                    key={x}
                    style={{
                      border: '1px solid #333',
                      width: '9mm',
                      height: '9mm',
                      verticalAlign: 'top',
                      fontSize: 9,
                    }}
                  >
                    {n}
                  </td>
                );
              return (
                <td key={x} className="num">
                  {n && <small>{n}</small>}
                  <input
                    data-k={k}
                    value={got[k] ?? ''}
                    maxLength={2}
                    autoComplete="off"
                    className={
                      mine.has(k)
                        ? right(clue)
                          ? 'hit'
                          : 'pick'
                        : c.list.some((p) => right(p) && cells(p).includes(k))
                          ? 'hit'
                          : ''
                    }
                    aria-label={`${say(d.rowWord)} ${y + 1}, ${say(d.colWord)} ${x + 1}`}
                    onFocus={(e) => {
                      e.target.select();
                      if (!mine.has(k)) setNow(c.list.find((p) => cells(p).includes(k))!.id);
                    }}
                    onChange={(e) => {
                      const l = e.target.value
                        .toUpperCase()
                        .replace(/[^A-Z]/g, '')
                        .slice(-1);
                      write({ ...got, [k]: l });
                      const run = cells(clue);
                      if (l && run.includes(k)) focus(run[run.indexOf(k) + 1]);
                    }}
                    onKeyDown={(e) => {
                      const to = move(k, e.key);
                      if (to !== undefined) {
                        e.preventDefault();
                        focus(to);
                      } else if (e.key === 'Backspace' && !got[k])
                        focus(cells(clue)[cells(clue).indexOf(k) - 1]);
                    }}
                  />
                </td>
              );
            })}
          </tr>
        ))}
      </tbody>
    </table>
  );
  const clues = (live: boolean) =>
    ([1, 0] as const).map((dx) => (
      <div key={dx}>
        <h3>
          <Say text={dx ? d.across : d.down} />
        </h3>
        <ul className={live ? 'b-plan' : 'plain'}>
          {c.list
            .filter((p) => p.dx === dx)
            .map((p) =>
              live ? (
                <li key={p.id}>
                  <button
                    type="button"
                    aria-pressed={p.id === clue.id}
                    onClick={() => {
                      // Focus may choose a crossing word, so the pressed clue is set last.
                      focus(cells(p)[0]);
                      setNow(p.id);
                    }}
                  >
                    {p.n}. <Say text={p.clue} /> ({p.word.length} <Say text={d.letters} />){' '}
                    {right(p) && <Icon name="tick" size={18} />}
                  </button>
                </li>
              ) : (
                <li key={p.id}>
                  <b>{p.n}.</b> <Say text={p.clue} /> ({p.word.length})
                </li>
              ),
            )}
        </ul>
      </div>
    ));
  return (
    <>
      <p>
        <Say text={d.crossHow} /> <ReadButton small text={d.crossHow} />
      </p>
      <div className="b-two">
        <div>
          <div className="b-scroll">{table(true)}</div>
          <div className="note" aria-live="polite">
            <b>
              {clue.n} <Say text={clue.dx ? d.across : d.down} />:
            </b>{' '}
            <Say text={clue.clue} /> <ReadButton small text={clue.clue} />
            {right(clue) && (
              <p>
                <Icon name="tick" /> <Say text={d.right} />
              </p>
            )}
          </div>
          <form
            key={clue.id}
            onSubmit={(e) => {
              e.preventDefault();
              const v = (e.currentTarget.elements.namedItem('word') as HTMLInputElement).value
                .toUpperCase()
                .replace(/[^A-Z]/g, '');
              const next = { ...got };
              cells(clue).forEach((k, i) => {
                if (v[i]) next[k] = v[i];
              });
              write(next);
              if (v !== clue.word) play('hint');
            }}
          >
            <div className="row wrap">
              <input
                name="word"
                autoComplete="off"
                maxLength={clue.word.length}
                aria-label={`${clue.n} ${say(clue.dx ? d.across : d.down)}, ${clue.word.length} ${say(d.letters)}`}
              />
              <button className="btn" type="submit">
                <Say text={d.add} />
              </button>
              <Button
                icon="star"
                disabled={right(clue)}
                onClick={() => {
                  const i = cells(clue).findIndex((k, n) => got[k] !== clue.word[n]);
                  write({ ...got, [cells(clue)[i]]: clue.word[i] });
                }}
              >
                <Say text={d.hint} />
              </Button>
            </div>
          </form>
          {all && (
            <Good>
              <Say text={d.done} />
            </Good>
          )}
        </div>
        <div>{clues(true)}</div>
      </div>
      <Printable name={say(d.sheet)}>
        <h2>
          <Say text={d.sheet} />
        </h2>
        <p>
          <Say text={d.nameLine} />: ______________________
        </p>
        {table(false)}
        {clues(false)}
      </Printable>
    </>
  );
}
export default function F157({ data, finish }: ActivityProps) {
  const d = data as Data;
  const mine = useProfile()?.words;
  const [kind, setKind] = useState(0);
  const [seed, again] = useSeed();
  const own = useMemo(
    () =>
      WORDS.filter((w) => mine?.includes(w.id) && /^[a-z]{3,10}$/i.test(w.word)).map((w) => ({
        word: w.word.toUpperCase(),
        clue: w.meaning,
      })),
    [mine],
  );
  const starter = useMemo(() => d.words.map((w) => ({ ...w, word: w.word.toUpperCase() })), [d]);
  const list = own.length >= 5 ? own : starter;
  const Game = kind ? Cross : Search;
  return (
    <>
      <p className="note">
        <Say text={own.length >= 5 ? d.yours : d.starter} />
      </p>
      <Choice
        label={say(d.kind)}
        value={kind}
        options={d.kinds.map((k, i) => ({ value: i, label: say(k) }))}
        set={setKind}
      />
      <Game key={`${kind}-${seed}-${list.length}`} d={d} list={list} seed={seed} finish={finish} />
      <Button icon="again" onClick={again}>
        <Say text={d.fresh} />
      </Button>
    </>
  );
}
