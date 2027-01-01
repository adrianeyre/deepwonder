import { useState } from 'react';
import { z } from 'zod';
import { Chart, Line, type Note, type Text } from './c-shared';
import { Button, Good, Pic, ReadButton, Say, useMade, type ActivityProps } from './kit';
import { play } from '../audio/sound';
import { say, site } from '../content';

interface Page {
  site: string;
  day: Text;
  note: Text;
  fact: Note;
  clue?: Text;
  options: string[];
  creature: string;
}
const Shape = z.object({ at: z.number().int().min(0).max(5) });
export default function F162({ data, finish }: ActivityProps) {
  const d = data as unknown as { pages: Page[] } & Record<
    | 'label'
    | 'fiction'
    | 'fact'
    | 'where'
    | 'no'
    | 'saved'
    | 'map'
    | 'page'
    | 'end'
    | 'again'
    | 'last'
    | 'go',
    Text
  >;
  const [{ at }, save] = useMade('F162', Shape, { at: 0 });
  const [tried, setTried] = useState<string[]>([]);
  const p = d.pages[at];
  const route = d.pages.slice(0, at + 1).map((x) => site(x.site).position);
  const go = (n: number) => {
    save({ at: n });
    setTried([]);
    if (n === d.pages.length) finish();
  };
  return (
    <>
      <p className="note">
        <Say text={d.label} /> <ReadButton small text={d.label} />
      </p>
      <Chart
        tall={42}
        label={say(d.map)}
        past={route}
        marks={d.pages.slice(0, at + 1).map((x, i) => ({
          at: site(x.site).position,
          here: i === at,
          done: i < at,
          name: i === at ? site(x.site).name : undefined,
        }))}
      />
      {p ? (
        <div key={at}>
          <article className="c-page">
            <span className="c-tag">
              <Say text={d.fiction} />
            </span>
            <h3>
              <Say text={p.day} />: {site(p.site).name}
            </h3>
            <div className="c-two">
              <p className="lead">
                <i>
                  <Say text={p.note} />
                </i>{' '}
                <ReadButton small text={p.note} />
              </p>
              <Pic id={p.creature} size={230} />
            </div>
          </article>
          <Good>
            <b>
              <Say text={d.fact} />
            </b>
            <Line note={p.fact} />
          </Good>
          {p.clue ? (
            <>
              <article className="c-page">
                <i>
                  <Say text={p.clue} />
                </i>{' '}
                <ReadButton small text={p.clue} />
              </article>
              <p className="lead">
                <Say text={d.where} />
              </p>
              <ul className="options">
                {p.options.map((o) => (
                  <li key={o}>
                    <button
                      type="button"
                      disabled={tried.includes(o)}
                      onClick={() => {
                        if (o === d.pages[at + 1].site) {
                          play('right');
                          go(at + 1);
                        } else {
                          play('hint');
                          setTried([...tried, o]);
                        }
                      }}
                    >
                      {site(o).name}
                    </button>
                  </li>
                ))}
              </ul>
              <p aria-live="polite">{tried.length > 0 && <Say text={d.no} />}</p>
            </>
          ) : (
            <Button kind="main" onClick={() => go(at + 1)}>
              <Say text={d.go} />
            </Button>
          )}
        </div>
      ) : (
        <>
          <article className="c-page">
            <span className="c-tag">
              <Say text={d.fiction} />
            </span>
            <h3>
              <Say text={d.end} />
            </h3>
            <p className="lead">
              <i>
                <Say text={d.last} />
              </i>{' '}
              <ReadButton small text={d.last} />
            </p>
          </article>
          <Button icon="again" onClick={() => go(0)}>
            <Say text={d.again} />
          </Button>
        </>
      )}
      <p>
        <small>
          <Say text={d.saved} />
        </small>
      </p>
    </>
  );
}
