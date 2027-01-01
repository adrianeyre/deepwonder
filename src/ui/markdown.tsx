import { Fragment, type ReactNode } from 'react';

/** Links, bold and code inside a line. Everything becomes React elements, so no HTML in the text ever runs. */
export function inline(text: string): ReactNode[] {
  const out: ReactNode[] = [];
  const pattern = /\[([^\]]+)\]\((https:\/\/[^\s)]+)\)|\*\*([^*]+)\*\*|`([^`]+)`/g;
  let at = 0;
  for (const m of text.matchAll(pattern)) {
    if (m.index > at) out.push(text.slice(at, m.index));
    if (m[2])
      out.push(
        <a key={m.index} href={m[2]} target="_blank" rel="noopener noreferrer">
          {m[1]}
          <span className="visually-hidden"> (opens in a new tab)</span>
        </a>,
      );
    else if (m[3]) out.push(<b key={m.index}>{m[3]}</b>);
    else out.push(<code key={m.index}>{m[4]}</code>);
    at = m.index + m[0].length;
  }
  if (at < text.length) out.push(text.slice(at));
  return out;
}

/** The small part of Markdown that semantic-release writes: headings, lists and paragraphs. */
export function Markdown({ text }: { text: string }) {
  const out: ReactNode[] = [];
  let list: string[] = [];
  const flush = () => {
    if (list.length)
      out.push(
        <ul key={out.length}>
          {list.map((l, i) => (
            <li key={i}>{inline(l)}</li>
          ))}
        </ul>,
      );
    list = [];
  };
  let top = 0;
  for (const raw of text.split('\n')) {
    const line = raw.trim();
    const item = /^[*-] (.+)$/.exec(line);
    if (item) {
      list.push(item[1]);
      continue;
    }
    if (!line) continue;
    flush();
    const head = /^(#{1,6}) (.+)$/.exec(line);
    // A page has its own title, so releases start one level below it, whatever level the file uses.
    if (head) {
      const release = /^\[?\d+\.\d+\.\d+/.test(head[2]);
      if (release) top = head[1].length;
      if (release) out.push(<h3 key={out.length}>{inline(head[2])}</h3>);
      else if (top) out.push(<h4 key={out.length}>{inline(head[2])}</h4>);
    } else out.push(<p key={out.length}>{inline(line)}</p>);
  }
  flush();
  return <Fragment>{out}</Fragment>;
}
