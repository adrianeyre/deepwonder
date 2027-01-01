import { useState } from 'react';
import type { Text } from './c-shared';
import {
  Button,
  Choice,
  Good,
  Pic,
  ReadButton,
  Rich,
  Say,
  Source,
  shuffled,
  useScanned,
  type ActivityProps,
} from './kit';
import { play } from '../audio/sound';
import { CREATURES, creature, say } from '../content';
import { WORDS, spokenWord } from '../content/words';
import { useProfile } from '../game/store';

type Tab = 'hunt' | 'mine' | 'match';
export default function F37({ data, finish }: ActivityProps) {
  const d = data as Record<string, Text> & { tabs: Record<Tab, Text> };
  const p = useProfile();
  const scanned = useScanned();
  const [tab, setTab] = useState<Tab>('hunt');
  const [n, setN] = useState(0);
  const [q, setQ] = useState('');
  const [round, setRound] = useState(0);
  const [tried, setTried] = useState<string[]>([]);
  const mine = WORDS.filter((w) => p?.words.includes(w.id));
  // Facts about Creatures the Player has met come first. Before that, the tropical reef is a good start.
  const known = scanned.length
    ? scanned.map(creature).filter(Boolean)
    : CREATURES.filter((c) => c.site === 'reef');
  const facts = known.flatMap((c) =>
    c.facts
      .filter((f) => !f.behaviour || p?.seen.includes(`${c.id}:${f.id}`) || !scanned.length)
      .filter((f) => WORDS.some((w) => new RegExp(`\\b${w.word}s?\\b`, 'i').test(say(f.text))))
      .map((f) => ({ c, f })),
  );
  const hunt = facts.length ? shuffled(facts, 7)[n % facts.length] : null;
  const list = shuffled(mine, 11);
  const target = list[round % Math.max(1, list.length)];
  const options = target
    ? shuffled(
        [
          target,
          ...shuffled(
            WORDS.filter((w) => w.id !== target.id),
            round + 3,
          ).slice(0, 2),
        ],
        round + 5,
      )
    : [];
  const solved = tried.includes(target?.id ?? '');
  return (
    <>
      <Choice
        label={say(d.tabsLabel)}
        value={tab}
        set={setTab}
        options={(['hunt', 'mine', 'match'] as const).map((v) => ({ value: v, label: say(d.tabs[v]) }))}
      />
      <p>
        <Say text={d.collected} />: <b>{mine.length}</b> / {WORDS.length}
      </p>
      {tab === 'hunt' && hunt && (
        <>
          <p>
            <Say text={d.hunt} />
          </p>
          <div className="c-page" key={`${hunt.c.id}${hunt.f.id}`}>
            <Pic id={hunt.c.id} size={220} />
            <h3>{hunt.c.name}</h3>
            <p className="lead">
              <Rich text={hunt.f.text} /> <ReadButton small text={hunt.f.text} />
            </p>
            <Source id={hunt.f.source} />
          </div>
          <Button kind="main" onClick={() => setN(n + 1)}>
            <Say text={d.another} />
          </Button>
        </>
      )}
      {tab === 'mine' &&
        (mine.length ? (
          <>
            <label className="search">
              <Say text={d.search} />
              <input type="search" value={q} onChange={(e) => setQ(e.target.value)} />
            </label>
            <dl>
              {mine
                .filter((w) => w.word.toLowerCase().includes(q.toLowerCase()))
                .map((w) => (
                  <div key={w.id} className="entry">
                    <dt>
                      <b>{w.word}</b>{' '}
                      <small>
                        <Say text={d.sayIt} />: <i>{w.say}</i>
                      </small>
                    </dt>
                    <dd>
                      <Say text={w.meaning} /> <ReadButton small text={spokenWord(w)} pack="words" />
                    </dd>
                  </div>
                ))}
            </dl>
          </>
        ) : (
          <p className="note">
            <Say text={d.none} />
          </p>
        ))}
      {tab === 'match' &&
        (mine.length < 3 || !target ? (
          <p className="note">
            <Say text={d.need} />
          </p>
        ) : (
          <>
            <p className="eyebrow">
              <Say text={d.which} />
            </p>
            <p className="lead">
              <Say text={target.meaning} /> <ReadButton small text={target.meaning} pack="words" />
            </p>
            <ul className="options">
              {options.map((w) => (
                <li key={w.id}>
                  <button
                    type="button"
                    className={solved && w.id === target.id ? 'right' : ''}
                    disabled={(tried.includes(w.id) && w.id !== target.id) || (solved && w.id !== target.id)}
                    onClick={() => {
                      if (solved) return;
                      setTried([...tried, w.id]);
                      play(w.id === target.id ? 'right' : 'hint');
                      if (w.id === target.id && round === 2) finish();
                    }}
                  >
                    {w.word} <small>({w.say})</small>
                  </button>
                </li>
              ))}
            </ul>
            <div aria-live="polite">
              {!solved && tried.length > 0 && (
                <p className="note">
                  <Say text={d.hint} />
                </p>
              )}
              {solved && (
                <Good>
                  <p>
                    <Say text={d.well} /> <Say text={d.rounds} />: {round + 1}
                  </p>
                  <Button
                    onClick={() => {
                      setRound(round + 1);
                      setTried([]);
                    }}
                  >
                    <Say text={d.more} />
                  </Button>
                </Good>
              )}
            </div>
          </>
        ))}
    </>
  );
}
