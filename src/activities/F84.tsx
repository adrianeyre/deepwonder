import { useEffect, useRef, useState } from 'react';
import { z } from 'zod';
import { site as siteOf } from '../content';
import { useProfile } from '../game/store';
import { GrownupGate } from '../ui/More';
import { Button, Good, Icon, useMade, type ActivityProps } from './kit';
import { listClips, removeClip, type Clip } from './D-clips';
import { PicturePicker, TextBox, swap, uid, usePictures, words, type Picture, type Ui } from './D-shared';
import { HEIGHT, PicTile, WIDTH, canExport, playFilm, type Part } from './D-film';

const Item = z.object({
  id: z.string().max(12),
  kind: z.enum(['clip', 'picture']),
  ref: z.string().max(60),
  caption: z.string().max(90),
});
const Shape = z.object({ title: z.string().max(40), items: z.array(Item).max(24) });
type Film = z.infer<typeof Shape>;
const EMPTY: Film = { title: '', items: [] };
const STILL = 5;
const MOST = 24;

export default function F84({ data, finish }: ActivityProps) {
  const w = words((data as { ui: Ui }).ui);
  const owner = useProfile()?.id ?? '';
  const [film, save] = useMade('F84', Shape, EMPTY);
  const [clips, setClips] = useState<(Clip & { url: string })[] | null>(null);
  const pictures = usePictures();
  const [asking, setAsking] = useState<string | null>(null);
  const [turn, setTurn] = useState(0);
  const [pick, setPick] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    let urls: string[] = [];
    void listClips(owner).then((list) => {
      if (!live) return;
      const all = list.map((c) => ({ ...c, url: URL.createObjectURL(c.blob) }));
      urls = all.map((c) => c.url);
      setClips(all);
    });
    return () => {
      live = false;
      for (const u of urls) URL.revokeObjectURL(u);
    };
  }, [owner, turn]);
  if (!clips || !pictures) return null;
  const add = (kind: 'clip' | 'picture', ref: string) =>
    save({ ...film, items: [...film.items, { id: uid(), kind, ref, caption: '' }].slice(0, MOST) });
  const nameOf = (c: Clip) =>
    w('clip', { site: siteOf(c.site)?.name ?? c.site, n: Math.max(1, Math.round(c.seconds)) });
  const find = (
    i: Film['items'][number],
  ): { name: string; clip?: (typeof clips)[number]; pic?: Picture } | null => {
    if (i.kind === 'clip') {
      const clip = clips.find((c) => c.id === i.ref);
      return clip ? { name: nameOf(clip), clip } : null;
    }
    const pic = pictures.find((p) => p.key === i.ref);
    return pic ? { name: w('picture', { name: pic.name }), pic } : null;
  };
  const parts: Part[] = film.items.flatMap((i) => {
    const f = find(i);
    if (!f) return [];
    return [
      {
        src: f.clip?.url ?? f.pic!.src,
        video: !!f.clip,
        photo: !!f.pic?.photo,
        seconds: f.clip ? Math.max(0.5, f.clip.seconds) : STILL,
        caption: i.caption,
      },
    ];
  });
  const used = clips.reduce((n, c) => n + c.size, 0);
  return (
    <div>
      <p className="note">{w('note')}</p>
      <h3>{w('clips')}</h3>
      {clips.length === 0 && <p>{w('none')}</p>}
      <ul className="photos">
        {clips.map((c) => (
          <li key={c.id}>
            <video
              src={c.url}
              muted
              playsInline
              preload="metadata"
              style={{ width: '100%', borderRadius: 10 }}
            />
            <span>{nameOf(c)}</span>
            {asking === c.id ? (
              <span className="row wrap" role="alert">
                {w('sure')}
                <Button
                  onClick={() => {
                    setAsking(null);
                    void removeClip(c.id).then(() => setTurn((n) => n + 1));
                  }}
                >
                  {w('yes')}
                </Button>
                <Button kind="main" onClick={() => setAsking(null)}>
                  {w('no')}
                </Button>
              </span>
            ) : (
              <span className="row wrap">
                <Button
                  aria-label={w('add', { name: nameOf(c) })}
                  disabled={film.items.length >= MOST}
                  onClick={() => add('clip', c.id)}
                >
                  {w('addClip')}
                </Button>
                <Button
                  kind="quiet"
                  icon="bin"
                  aria-label={`${w('del')}: ${nameOf(c)}`}
                  onClick={() => setAsking(c.id)}
                />
              </span>
            )}
          </li>
        ))}
      </ul>
      <p>
        <Icon name="gear" size={18} /> {w('space', { mb: (used / 1e6).toFixed(1) })}
      </p>
      <PicturePicker label={w('addPic')} list={pictures} value={pick} set={setPick} />
      <Button disabled={!pick || film.items.length >= MOST} onClick={() => pick && add('picture', pick)}>
        {w('addClip')}
      </Button>
      <h3>{w('film')}</h3>
      <p>{w('tips')}</p>
      <TextBox label={w('title')} value={film.title} max={40} set={(title) => save({ ...film, title })} />
      <div aria-live="polite">{film.items.length >= MOST && <p className="note">{w('full')}</p>}</div>
      {film.items.length === 0 && <p>{w('empty')}</p>}
      <ol style={{ listStyle: 'none', padding: 0 }}>
        {film.items.map((i, n) => {
          const f = find(i);
          return (
            <li
              key={i.id}
              className="entry"
              style={{ display: 'flex', flexWrap: 'wrap', gap: 12, alignItems: 'center' }}
            >
              <b>{n + 1}</b>
              {f ? <PicTile video={!!f.clip} src={f.clip?.url ?? f.pic!.src} /> : null}
              <div style={{ flex: '1 1 16rem' }}>
                <span>{f?.name ?? w('gone')}</span>
                <TextBox
                  label={w('caption', { n: n + 1 })}
                  value={i.caption}
                  max={90}
                  set={(caption) =>
                    save({ ...film, items: film.items.map((x) => (x.id === i.id ? { ...x, caption } : x)) })
                  }
                />
              </div>
              <Button
                kind="round"
                icon="up"
                disabled={n === 0}
                aria-label={w('earlier', { n: n + 1 })}
                onClick={() => save({ ...film, items: swap(film.items, n, n - 1) })}
              />
              <Button
                kind="round"
                icon="down"
                disabled={n === film.items.length - 1}
                aria-label={w('later', { n: n + 1 })}
                onClick={() => save({ ...film, items: swap(film.items, n, n + 1) })}
              />
              <Button
                kind="round"
                icon="close"
                aria-label={w('out', { n: n + 1 })}
                onClick={() => save({ ...film, items: film.items.filter((x) => x.id !== i.id) })}
              />
            </li>
          );
        })}
      </ol>
      {parts.length > 0 && (
        <Screen w={w} parts={parts} title={film.title.trim() || w('untitled')} finish={finish} />
      )}
    </div>
  );
}
function Screen({
  w,
  parts,
  title,
  finish,
}: {
  w: ReturnType<typeof words>;
  parts: Part[];
  title: string;
  finish: () => void;
}) {
  const ref = useRef<HTMLCanvasElement>(null);
  const stop = useRef<AbortController | null>(null);
  const [state, setState] = useState<{ part: number; done: number; file: boolean } | null>(null);
  const [open, setOpen] = useState(false);
  const [ready, setReady] = useState(false);
  useEffect(() => () => stop.current?.abort(), []);
  const run = async (file: boolean) => {
    const c = ref.current;
    if (!c) return;
    stop.current?.abort();
    const a = new AbortController();
    stop.current = a;
    setReady(false);
    setState({ part: 0, done: 0, file });
    const blob = await playFilm(c, { title, by: w('by'), parts }, file, a.signal, (part, done) =>
      setState({ part, done, file }),
    );
    if (a.signal.aborted) return;
    setState(null);
    finish();
    if (blob) {
      setReady(true);
      const link = document.createElement('a');
      link.href = URL.createObjectURL(blob);
      link.download = `deepwonder-film.${blob.type.includes('mp4') ? 'mp4' : 'webm'}`;
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 20000);
    }
  };
  const halt = () => {
    stop.current?.abort();
    setState(null);
  };
  return (
    <>
      <canvas
        ref={ref}
        width={WIDTH}
        height={HEIGHT}
        className="drawing"
        // oxlint-disable-next-line jsx-a11y/prefer-tag-over-role
        role="img"
        aria-label={w('screen', {
          title,
          n: (state?.part ?? 0) + 1,
          all: parts.length,
          caption: parts[state?.part ?? 0]?.caption ?? '',
        })}
        style={{ background: '#062a38', aspectRatio: '16 / 9' }}
      />
      <div className="row wrap">
        {state ? (
          <Button kind="main" icon="pause" onClick={halt}>
            {w('stop')}
          </Button>
        ) : (
          <Button kind="main" icon="play" onClick={() => void run(false)}>
            {w('play')}
          </Button>
        )}
        {!open && <Button onClick={() => setOpen(true)}>{w('export')}</Button>}
      </div>
      <div aria-live="polite">
        {state?.file && <p>{w('making', { n: Math.round(state.done * 10) * 10 })}</p>}
        {ready && <Good>{w('ready')}</Good>}
      </div>
      {open && (
        <GrownupGate>
          <p>{w('exportNote')}</p>
          {canExport() ? (
            <Button kind="main" disabled={!!state} onClick={() => void run(true)}>
              {w('make')}
            </Button>
          ) : (
            <p>{w('cannot')}</p>
          )}
        </GrownupGate>
      )}
    </>
  );
}
