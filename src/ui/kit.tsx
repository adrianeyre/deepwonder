import { useEffect, useId, useRef, type ReactNode } from 'react';
import { loadPack, readAloud } from '../audio/speech';
import { play } from '../audio/sound';
import { say, t, type Text, type UiKey } from '../content';
import { padName, usePad } from '../game/pad';
import { openPanel, useGame } from '../game/store';
import { Overlays } from './Overlays';
import { useFooterSpace } from './height';
import { useWindow } from './window';
import { Icon } from './icons';

export function Button({
  children,
  icon,
  onClick,
  kind = 'plain',
  ...rest
}: {
  children?: ReactNode;
  icon?: string;
  kind?: 'plain' | 'main' | 'quiet' | 'round' | 'danger';
} & React.ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button
      type="button"
      className={`btn ${kind}`}
      onClick={(e) => {
        play('tap');
        onClick?.(e);
      }}
      {...rest}
    >
      {icon && <Icon name={icon} />}
      {children && <span>{children}</span>}
    </button>
  );
}

/** Reads text aloud when pressed. Every page of learning has one. `pack` names narration that is not loaded yet. */
export function ReadButton({
  text,
  small,
  pack,
  about,
}: {
  text: Text | Text[];
  small?: boolean;
  pack?: string;
  /** What will be read, for a screen reader. It tells many of these buttons in one list apart. */
  about?: Text;
}) {
  return (
    <button
      type="button"
      className={`btn read ${small ? 'small' : ''}`}
      onClick={() => {
        if (pack) void loadPack(pack);
        readAloud(text);
      }}
      aria-label={about ? `${t('readAloud')}: ${say(about)}` : t('readAloud')}
    >
      <Icon name="speak" size={small ? 18 : 22} />
      {!small && <span>{t('readAloud')}</span>}
    </button>
  );
}
/** Content text at the Player's reading level. */
export const Say = ({ text }: { text: Text }) => <>{say(text)}</>;

/** A page of the Logbook or a menu. The browser's own dialog keeps the focus inside and closes on Escape. */
export function Panel({
  title,
  children,
  onClose = () => openPanel(null),
  wide,
  tone = 'paper',
  back,
  footer,
}: {
  title: string;
  children: ReactNode;
  onClose?: () => void;
  wide?: boolean;
  tone?: 'paper' | 'night';
  back?: () => void;
  /** The main things to do on this page. They stay in sight while the page scrolls. */
  footer?: ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const win = useWindow(ref, wide ? 'wide' : 'page');
  useFooterSpace(ref);
  const diving = useGame((s) => s.screen === 'dive');
  const close = useRef(onClose);
  useEffect(() => {
    close.current = onClose;
  });
  useEffect(() => {
    const d = ref.current;
    if (!d) return;
    const from = document.activeElement as HTMLElement | null;
    if (!d.open) d.showModal();
    return () => {
      d.close();
      from?.focus?.();
    };
  }, []);
  // A small page leaves the Boat behind it free to use. A Dive stays paused, so there it still comes first.
  const modal = !win.small || diving;
  useEffect(() => {
    const d = ref.current;
    if (!d?.open || d.matches(':modal') === modal) return;
    d.close();
    if (modal) d.showModal();
    else d.show();
    d.querySelector<HTMLElement>(modal ? 'h2' : '.window-back')?.focus();
  }, [modal]);
  // A long page with nothing to press can still be scrolled with the keyboard.
  useEffect(() => {
    const body = ref.current?.querySelector<HTMLElement>('.panel-body');
    if (body?.querySelector('button, a, input, summary')) body.removeAttribute('tabindex');
    else body?.setAttribute('tabindex', '0');
  });
  // A new page inside the same panel starts at the top, with its heading focused.
  useEffect(() => {
    ref.current?.querySelector('.panel-body')?.scrollTo(0, 0);
    ref.current?.querySelector<HTMLElement>('h2')?.focus();
  }, [title]);
  return (
    <dialog
      ref={ref}
      className={`panel ${tone} ${wide ? 'wide' : ''} ${win.className}`}
      style={win.style}
      aria-labelledby="panel-title"
      onCancel={(e) => {
        e.preventDefault();
        close.current();
      }}
      onKeyDown={(e) => {
        // The browser closes only a dialog that covers everything.
        if (e.key === 'Escape' && !modal) close.current();
      }}
    >
      <header {...win.bar}>
        {back && (
          <button type="button" className="btn round back" onClick={back} aria-label={t('back')}>
            <Icon name="back" />
          </button>
        )}
        <h2 id="panel-title" tabIndex={-1}>
          {title}
        </h2>
        {win.tools}
        <button type="button" className="btn round" onClick={onClose} aria-label={t('close')}>
          <Icon name="close" />
        </button>
      </header>
      <div className="panel-body">{children}</div>
      {footer && <footer className="panel-footer">{footer}</footer>}
      <PadHint />
      {win.grip}
      <Overlays />
    </dialog>
  );
}

export function Toggle({
  label,
  note,
  on,
  set,
}: {
  label: string;
  note?: string;
  on: boolean;
  set: (v: boolean) => void;
}) {
  return (
    <button type="button" role="switch" aria-checked={on} className="toggle" onClick={() => set(!on)}>
      <span className="track" aria-hidden="true">
        <i />
      </span>
      <span>
        <b>{label}</b>
        {note && <small>{note}</small>}
      </span>
      <em aria-hidden="true">{t(on ? 'on' : 'off')}</em>
    </button>
  );
}
export function Choice<T extends string | number>({
  label,
  value,
  options,
  set,
  read,
}: {
  label: string;
  value: T;
  /** `sym` names a picture for symbol support. */
  options: { value: T; label: string; sym?: string }[];
  set: (v: T) => void;
  /** The narration that says every option. With it, the choices can be read aloud. */
  read?: string;
}) {
  return (
    <fieldset className="choice">
      <legend>
        {label}
        {read && (
          <ReadButton
            small
            pack={read}
            text={[label, ...options.map((o) => o.label)].map((s) => ({ easy: s, full: s }))}
          />
        )}
      </legend>
      <div>
        {options.map((o) => (
          <button
            key={String(o.value)}
            type="button"
            aria-pressed={o.value === value}
            onClick={() => set(o.value)}
          >
            {o.sym && <Sym id={o.sym} />}
            {o.label}
          </button>
        ))}
      </div>
    </fieldset>
  );
}
export function Slider({
  label,
  value,
  min = 0,
  max = 1,
  step = 0.1,
  set,
  show,
}: {
  label: string;
  value: number;
  min?: number;
  max?: number;
  step?: number;
  set: (v: number) => void;
  show?: string;
}) {
  const id = useId();
  return (
    // The output could take a label too, and it comes first, so the label has to say that it is for the slider.
    <label className="slider" htmlFor={id}>
      <span>
        <span id={`${id}l`}>{label}</span> <output>{show ?? value}</output>
      </span>
      <input
        id={id}
        aria-labelledby={`${id}l`}
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(e) => set(Number(e.target.value))}
        aria-valuetext={show}
        style={{ '--fill': `${((value - min) / (max - min)) * 100}%` } as React.CSSProperties}
      />
    </label>
  );
}
/** The picture for each key word, for children who are starting to read. */
export const SYMBOLS: Record<string, string> = {
  dive: 'mask',
  finish: 'home',
  boat: 'home',
  air: 'air',
  depth: 'down',
  captain: 'captain',
  creature: 'eyes',
  facts: 'bulb',
  hint: 'bulb',
  right: 'tick',
  question: 'question',
  next: 'next',
  done: 'tick',
  choose: 'tick',
  chosen: 'tick',
  mission: 'flag',
  explore: 'compass',
  skip: 'next',
  different: 'question',
  // Ways of Exploring
  scuba: 'mask',
  snorkel: 'swimmer',
  submarine: 'submarine',
  expedition: 'submarine',
  // What a Mission asks for
  'goal-scan': 'search',
  'goal-scanAny': 'search',
  'goal-behaviour': 'eyes',
  'goal-photo': 'camera',
  'goal-litter': 'litter',
  'goal-depth': 'down',
  'goal-signal': 'hand',
  'goal-sonar': 'sonar',
  // When to dive
  day: 'sun',
  night: 'night',
  calm: 'sun',
  windy: 'wind',
  storm: 'storm',
  spring: 'spring',
  summer: 'sun',
  autumn: 'autumn',
  winter: 'winter',
  low: 'down',
  high: 'up',
  // What the Logbook says about a Creature
  size: 'size',
  diet: 'food',
  range: 'globe',
  nowNight: 'night',
  nowSeason: 'sun',
  status: 'health',
  // The pages of the Logbook
  'tab-creatures': 'eyes',
  'tab-pairs': 'partners',
  'tab-science': 'flask',
  'tab-wrecks': 'wreck',
  'tab-words': 'book',
  'tab-signals': 'hand',
  'tab-litter': 'litter',
  'tab-me': 'person',
  // What a Player earns
  rank: 'medal',
  upgrades: 'tool',
  badges: 'star',
};
/** The picture for a key word. It shows only when symbol support is on, and always with the words themselves. */
export function Sym({ id }: { id: string }) {
  const on = useGame((s) => s.settings.symbols);
  return on && SYMBOLS[id] ? (
    <span className="symbol">
      <Icon name={SYMBOLS[id]} size={30} />
    </span>
  ) : null;
}
export const Word = ({ id, children }: { id: string; children: ReactNode }) => (
  <>
    <Sym id={id} />
    {children}
  </>
);
/** What the main buttons of a gamepad do on a page. */
export function PadHint() {
  const pad = usePad();
  const oneSwitch = useGame((s) => s.settings.oneSwitch);
  if (!pad || oneSwitch) return null;
  return (
    <p className="pad-hint">
      {t('padHint', { choose: padName(0, pad), back: padName(1, pad), menu: padName(9, pad) })}
    </p>
  );
}
export const thumb = (id: string) => `${import.meta.env.BASE_URL}thumbs/${id}.webp`;
export const key = (k: string) => k as UiKey;
