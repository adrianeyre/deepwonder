import { useState } from 'react';
import { z } from 'zod';
import { Button, Good, Icon, useMade, type ActivityProps, type Text } from './kit';
import { TextBox, fill, swap, uid, words, type Ui } from './D-shared';

const Question = z.object({
  id: z.string().max(12),
  q: z.string().max(140),
  o: z.array(z.string().max(60)).min(2).max(4),
  right: z.number().int().min(0).max(3),
  why: z.string().max(140),
});
const Quiz = z.object({ id: z.string().max(12), title: z.string().max(40), qs: z.array(Question).max(10) });
const Shape = z.object({ quizzes: z.array(Quiz).max(5) });
type Quiz = z.infer<typeof Quiz>;
type Question = z.infer<typeof Question>;
interface Data {
  ui: Ui;
  example: { title: Text; qs: { q: Text; o: Text[]; right: number; why: Text }[] };
}
const EMPTY: z.infer<typeof Shape> = { quizzes: [] };
const blank = (): Question => ({ id: uid(), q: '', o: ['', ''], right: 0, why: '' });
/** Questions that are ready to be played, with empty answers left out. */
const ready = (z: Quiz) =>
  z.qs.flatMap((q) => {
    const o = q.o.map((text, i) => ({ text: text.trim(), right: i === q.right })).filter((x) => x.text);
    return q.q.trim() && o.length > 1 && o.some((x) => x.right) ? [{ ...q, o }] : [];
  });

export default function F180({ data, finish }: ActivityProps) {
  const d = data as Data;
  const w = words(d.ui);
  const [made, save] = useMade('F180', Shape, EMPTY);
  const [view, setView] = useState<{ id: string; as: 'edit' | 'play' } | null>(null);
  const [asking, setAsking] = useState<string | null>(null);
  const quiz = made.quizzes.find((q) => q.id === view?.id);
  const put = (q: Quiz) => save({ quizzes: made.quizzes.map((x) => (x.id === q.id ? q : x)) });
  const add = (q: Omit<Quiz, 'id'>) => {
    const id = uid();
    save({ quizzes: [...made.quizzes, { id, ...q }] });
    setView({ id, as: 'edit' });
  };
  if (quiz && view?.as === 'play')
    return <Play quiz={quiz} w={w} close={() => setView(null)} finish={finish} />;
  if (quiz)
    return (
      <Edit
        quiz={quiz}
        w={w}
        put={put}
        close={() => setView(null)}
        play={() => setView({ id: quiz.id, as: 'play' })}
      />
    );
  return (
    <div>
      <p className="note">{w('stay')}</p>
      <h3>{w('mine')}</h3>
      {made.quizzes.length === 0 && <p>{w('none')}</p>}
      <ul style={{ listStyle: 'none', padding: 0 }}>
        {made.quizzes.map((q) => {
          const name = q.title.trim() || w('untitled');
          return (
            <li key={q.id} className="entry">
              <b style={{ overflowWrap: 'anywhere' }}>{name}</b>
              <Made text={w('made')} />
              <p style={{ margin: '0.2rem 0' }}>{w('count', { n: q.qs.length })}</p>
              {asking === q.id ? (
                <div className="row wrap" role="alert">
                  {w('sure')}
                  <Button
                    onClick={() => {
                      save({ quizzes: made.quizzes.filter((x) => x.id !== q.id) });
                      setAsking(null);
                    }}
                  >
                    {w('yes')}
                  </Button>
                  <Button kind="main" onClick={() => setAsking(null)}>
                    {w('no')}
                  </Button>
                </div>
              ) : (
                <div className="row wrap">
                  <Button
                    kind="main"
                    icon="play"
                    disabled={!ready(q).length}
                    onClick={() => setView({ id: q.id, as: 'play' })}
                  >
                    {w('play')}
                  </Button>
                  <Button icon="tool" onClick={() => setView({ id: q.id, as: 'edit' })}>
                    {w('edit')}
                  </Button>
                  <Button
                    kind="quiet"
                    icon="bin"
                    aria-label={w('del', { name })}
                    onClick={() => setAsking(q.id)}
                  />
                </div>
              )}
            </li>
          );
        })}
      </ul>
      {made.quizzes.length < 5 ? (
        <div className="row wrap">
          <Button
            kind={made.quizzes.length ? undefined : 'main'}
            onClick={() => add({ title: '', qs: [blank()] })}
          >
            {w('make')}
          </Button>
          <Button
            onClick={() =>
              add({
                title: fill(d.example.title),
                qs: d.example.qs.map((q) => ({
                  id: uid(),
                  q: fill(q.q),
                  o: q.o.map((x) => fill(x)),
                  right: q.right,
                  why: fill(q.why),
                })),
              })
            }
          >
            {w('starter')}
          </Button>
        </div>
      ) : (
        <p>{w('full')}</p>
      )}
      <p>{w('tips')}</p>
    </div>
  );
}
const Made = ({ text }: { text: string }) => (
  <span
    style={{
      display: 'inline-flex',
      gap: 6,
      alignItems: 'center',
      marginLeft: 10,
      padding: '0.1rem 0.6rem',
      border: '2px solid #0c2b38',
      borderRadius: 99,
      fontWeight: 700,
      fontSize: '0.9rem',
    }}
  >
    <Icon name="person" size={16} /> {text}
  </span>
);
type W = ReturnType<typeof words>;
function Edit({
  quiz,
  w,
  put,
  close,
  play,
}: {
  quiz: Quiz;
  w: W;
  put: (q: Quiz) => void;
  close: () => void;
  play: () => void;
}) {
  const set = (i: number, x: Partial<Question>) =>
    put({ ...quiz, qs: quiz.qs.map((q, k) => (k === i ? { ...q, ...x } : q)) });
  return (
    <div>
      <TextBox label={w('title')} value={quiz.title} max={40} set={(title) => put({ ...quiz, title })} />
      {quiz.qs.map((q, i) => (
        <fieldset
          key={q.id}
          className="entry"
          style={{
            border: '2px solid #b9ab86',
            borderRadius: 14,
            padding: '0.6rem 1rem',
            margin: '1rem 0',
            minWidth: 0,
          }}
        >
          <legend style={{ fontWeight: 700, padding: '0 0.4rem' }}>{w('qn', { n: i + 1 })}</legend>
          <TextBox label={w('ask')} value={q.q} max={140} long set={(v) => set(i, { q: v })} />
          {q.o.map((o, k) => (
            <div key={k} style={{ display: 'flex', gap: 10, alignItems: 'end', flexWrap: 'wrap' }}>
              <div style={{ flex: '1 1 14rem' }}>
                <TextBox
                  label={w('opt', { n: k + 1 })}
                  value={o}
                  max={60}
                  set={(v) => set(i, { o: q.o.map((x, m) => (m === k ? v : x)) })}
                />
              </div>
              <label
                style={{ display: 'flex', gap: 8, alignItems: 'center', minHeight: 48, marginBottom: 8 }}
              >
                <input
                  type="radio"
                  name={`right-${q.id}`}
                  checked={q.right === k}
                  onChange={() => set(i, { right: k })}
                  style={{ width: 24, height: 24 }}
                />
                {w('right')}
              </label>
              {q.o.length > 2 && (
                <Button
                  kind="round"
                  icon="close"
                  aria-label={w('dropOpt', { n: k + 1 })}
                  onClick={() =>
                    set(i, {
                      o: q.o.filter((_, m) => m !== k),
                      right: q.right === k ? 0 : q.right > k ? q.right - 1 : q.right,
                    })
                  }
                />
              )}
            </div>
          ))}
          {q.o.length < 4 && <Button onClick={() => set(i, { o: [...q.o, ''] })}>{w('addOpt')}</Button>}
          <TextBox label={w('why')} value={q.why} max={140} set={(why) => set(i, { why })} />
          <div className="row wrap">
            <Button
              kind="round"
              icon="up"
              disabled={i === 0}
              aria-label={w('up', { n: i + 1 })}
              onClick={() => put({ ...quiz, qs: swap(quiz.qs, i, i - 1) })}
            />
            <Button
              kind="round"
              icon="down"
              disabled={i === quiz.qs.length - 1}
              aria-label={w('down', { n: i + 1 })}
              onClick={() => put({ ...quiz, qs: swap(quiz.qs, i, i + 1) })}
            />
            <Button
              kind="quiet"
              icon="bin"
              aria-label={w('dropQ', { n: i + 1 })}
              onClick={() => put({ ...quiz, qs: quiz.qs.filter((x) => x.id !== q.id) })}
            />
          </div>
        </fieldset>
      ))}
      <p>{w('need')}</p>
      <div className="row wrap">
        <Button disabled={quiz.qs.length >= 10} onClick={() => put({ ...quiz, qs: [...quiz.qs, blank()] })}>
          {w('addQ')}
        </Button>
        <Button kind="main" icon="play" disabled={!ready(quiz).length} onClick={play}>
          {w('play')}
        </Button>
        <Button icon="tick" onClick={close}>
          {w('done')}
        </Button>
      </div>
    </div>
  );
}
function Play({ quiz, w, close, finish }: { quiz: Quiz; w: W; close: () => void; finish: () => void }) {
  const qs = ready(quiz);
  const [at, setAt] = useState(-1);
  const [picked, setPicked] = useState<number | null>(null);
  const [score, setScore] = useState(0);
  const q = qs[at];
  const head = (
    <header>
      <h3 style={{ overflowWrap: 'anywhere', marginBottom: 4 }}>
        {quiz.title.trim() || w('untitled')}
        <Made text={w('made')} />
      </h3>
      <p>{w('madeNote')}</p>
    </header>
  );
  if (at < 0)
    return (
      <div>
        {head}
        <p className="lead">{w('start')}</p>
        <div className="row wrap">
          <Button kind="main" icon="play" onClick={() => setAt(0)}>
            {w('go')}
          </Button>
          <Button onClick={close}>{w('back')}</Button>
        </div>
      </div>
    );
  if (!q)
    return (
      <div>
        {head}
        <Good>{w('end', { n: score, all: qs.length })}</Good>
        <div className="row wrap">
          <Button
            icon="again"
            onClick={() => {
              setAt(0);
              setScore(0);
              setPicked(null);
            }}
          >
            {w('again')}
          </Button>
          <Button kind="main" onClick={close}>
            {w('back')}
          </Button>
        </div>
      </div>
    );
  return (
    <div>
      {head}
      <p>{w('of', { n: at + 1, all: qs.length })}</p>
      <p className="lead" style={{ overflowWrap: 'anywhere' }}>
        {q.q}
      </p>
      <ul className="options">
        {q.o.map((o, i) => (
          <li key={i}>
            <button
              type="button"
              disabled={picked !== null}
              className={picked === null ? '' : o.right ? 'right' : ''}
              style={{ overflowWrap: 'anywhere' }}
              onClick={() => {
                setPicked(i);
                if (o.right) setScore(score + 1);
              }}
            >
              {o.text} {picked !== null && o.right && <Icon name="tick" size={18} />}
            </button>
          </li>
        ))}
      </ul>
      {picked !== null && (
        <Good>
          <p>
            {q.o[picked].right ? w('yesRight') : w('notYet', { a: q.o.find((o) => o.right)?.text ?? '' })}
          </p>
          {q.why.trim() && <p style={{ overflowWrap: 'anywhere' }}>{q.why}</p>}
          <Button
            kind="main"
            onClick={() => {
              setPicked(null);
              setAt(at + 1);
              if (at + 1 === qs.length) finish();
            }}
          >
            {w('next')}
          </Button>
        </Good>
      )}
    </div>
  );
}
