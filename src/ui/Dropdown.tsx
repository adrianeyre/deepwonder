import { useEffect, useId, useLayoutEffect, useRef, useState, type ReactNode } from 'react';
import { play } from '../audio/sound';
import { Icon } from './icons';

export interface Option {
  value: string;
  label: string;
}
export interface OptionGroup {
  label: string;
  options: Option[];
}

/** The list that is open now, if there is one. One-switch play and gamepads move through it first. */
export const openList = () => document.querySelector<HTMLElement>('.dropdown-list:popover-open');
/** Closes the open list and leaves everything around it as it was. */
export function closeList() {
  const list = openList();
  list?.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true, cancelable: true }));
  return !!list;
}

/**
 * Picks one thing from a list. The list opens in the top layer, so a page that scrolls never cuts it off.
 * Focus moves to the options themselves, so keys, a gamepad and one switch all work in the same way.
 */
export function Dropdown({
  label,
  value,
  options,
  set,
  full,
}: {
  label: ReactNode;
  value: string;
  options: (Option | OptionGroup)[];
  set: (value: string) => void;
  /** As wide as the space it is in. */
  full?: boolean;
}) {
  const id = useId();
  const [open, setOpen] = useState(false);
  const button = useRef<HTMLButtonElement>(null);
  const list = useRef<HTMLDivElement>(null);
  const typed = useRef({ text: '', at: 0 });
  const all = options.flatMap((o) => ('options' in o ? o.options : [o]));
  const items = () => [...(list.current?.querySelectorAll<HTMLElement>('[role="option"]') ?? [])];

  const close = (back = true) => {
    setOpen(false);
    if (back) button.current?.focus();
  };
  const choose = (v: string) => {
    play('tap');
    close();
    if (v !== value) set(v);
  };

  useLayoutEffect(() => {
    const l = list.current;
    const b = button.current;
    if (!open || !l || !b) return;
    // Below the button when there is room, and above it when there is more room there.
    const place = () => {
      const r = b.getBoundingClientRect();
      const below = innerHeight - r.bottom - 14;
      const above = r.top - 14;
      const up = below < Math.min(l.scrollHeight, 260) && above > below;
      l.style.maxHeight = `${Math.max(120, Math.min(up ? above : below, 420))}px`;
      l.style.minWidth = `${Math.min(r.width, innerWidth - 16)}px`;
      l.style.left = `${Math.max(8, Math.min(r.left, innerWidth - l.offsetWidth - 8))}px`;
      l.style.top = `${up ? r.top - 6 - l.offsetHeight : r.bottom + 6}px`;
    };
    l.showPopover();
    place();
    const chosen =
      l.querySelector<HTMLElement>('[aria-selected="true"]') ??
      l.querySelector<HTMLElement>('[role="option"]');
    chosen?.focus({ preventScroll: true });
    if (chosen) l.scrollTop = chosen.offsetTop - l.clientHeight / 2 + chosen.offsetHeight / 2;
    const moved = (e: Event) => {
      if (!(e.target instanceof Node && l.contains(e.target))) place();
    };
    window.addEventListener('scroll', moved, true);
    window.addEventListener('resize', place);
    return () => {
      window.removeEventListener('scroll', moved, true);
      window.removeEventListener('resize', place);
    };
  }, [open]);

  useEffect(() => {
    if (!open) return;
    const away = (e: PointerEvent) => {
      const at = e.target as Node;
      if (!list.current?.contains(at) && !button.current?.contains(at)) setOpen(false);
    };
    document.addEventListener('pointerdown', away, true);
    return () => document.removeEventListener('pointerdown', away, true);
  }, [open]);

  const keys = (e: React.KeyboardEvent) => {
    const all = items();
    const at = all.indexOf(document.activeElement as HTMLElement);
    const go = (i: number) => all[Math.max(0, Math.min(all.length - 1, i))]?.focus();
    const page = Math.max(
      1,
      Math.floor((list.current?.clientHeight ?? 0) / (all[0]?.offsetHeight || 48)) - 1,
    );
    const steps: Record<string, () => void> = {
      ArrowDown: () => go(at + 1),
      ArrowUp: () => go(at - 1),
      Home: () => go(0),
      End: () => go(all.length - 1),
      PageDown: () => go(at + page),
      PageUp: () => go(at - page),
      // Only the list closes. The page it is on stays open.
      Escape: () => close(),
      Tab: () => close(),
    };
    if (e.ctrlKey || e.metaKey || e.altKey || e.defaultPrevented) return;
    const now = performance.now();
    const typing = typed.current.text && now - typed.current.at < 700;
    if (steps[e.key]) steps[e.key]();
    else if (e.key.length === 1) {
      // Typing the start of a name jumps to it. The same letter again moves to the next one.
      const text = (typing ? typed.current.text : '') + e.key.toLocaleLowerCase();
      typed.current = { text, at: now };
      const same = text === text[0].repeat(text.length);
      const find = same ? text[0] : text;
      const from = same ? at + 1 : Math.max(at, 0);
      const order = [...all.slice(from), ...all.slice(0, from)];
      order.find((o) => o.textContent!.trim().toLocaleLowerCase().startsWith(find))?.focus();
    } else return;
    e.preventDefault();
    e.stopPropagation();
  };

  const option = (o: Option) => (
    <div
      key={o.value}
      role="option"
      tabIndex={-1}
      aria-selected={o.value === value}
      onClick={() => choose(o.value)}
      onKeyDown={(e) => {
        // A space can also be part of a name that is being typed.
        const typing = typed.current.text && performance.now() - typed.current.at < 700;
        if (e.key !== 'Enter' && (e.key !== ' ' || typing)) return;
        e.preventDefault();
        e.stopPropagation();
        choose(o.value);
      }}
      onPointerMove={(e) => {
        if (e.pointerType === 'mouse') e.currentTarget.focus({ preventScroll: true });
      }}
    >
      <Icon name="tick" />
      <span>{o.label}</span>
    </div>
  );
  return (
    <div className={`dropdown ${full ? 'full' : ''}`}>
      <span id={`${id}l`} className="dropdown-label">
        {label}
      </span>
      <button
        ref={button}
        type="button"
        className="dropdown-button"
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-controls={open ? `${id}o` : undefined}
        aria-labelledby={`${id}l ${id}v`}
        onClick={() => {
          play('tap');
          setOpen((o) => !o);
        }}
        onKeyDown={(e) => {
          if (open || (e.key !== 'ArrowDown' && e.key !== 'ArrowUp')) return;
          e.preventDefault();
          e.stopPropagation();
          setOpen(true);
        }}
      >
        <span id={`${id}v`}>{all.find((o) => o.value === value)?.label ?? ''}</span>
        <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true">
          <path
            d="M5 9l7 7 7-7"
            fill="none"
            stroke="currentColor"
            strokeWidth="3"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      </button>
      {open && (
        <div
          ref={list}
          id={`${id}o`}
          popover="manual"
          role="listbox"
          tabIndex={-1}
          aria-labelledby={`${id}l`}
          className="dropdown-list"
          onKeyDown={keys}
        >
          {options.map((o, i) =>
            'options' in o ? (
              <div key={o.label} role="group" aria-labelledby={`${id}g${i}`}>
                <div id={`${id}g${i}`} className="dropdown-group" role="presentation">
                  {o.label}
                </div>
                {o.options.map(option)}
              </div>
            ) : (
              option(o)
            ),
          )}
        </div>
      )}
    </div>
  );
}
