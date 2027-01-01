import { useGame } from '../game/store';

/** Simple line icons, drawn for this project. */
const P: Record<string, string> = {
  map: 'M3 6l6-2 6 2 6-2v14l-6 2-6-2-6 2zM9 4v14M15 6v14',
  book: 'M4 5c3-1 6-1 8 1 2-2 5-2 8-1v14c-3-1-6-1-8 1-2-2-5-2-8-1zM12 6v14',
  star: 'M12 3l2.7 5.8 6.3.8-4.6 4.3 1.2 6.3L12 17.1 6.4 20.2l1.2-6.3L3 9.6l6.3-.8z',
  flag: 'M5 21V4c5-3 8 3 14 0v10c-6 3-9-3-14 0',
  gear: 'M12 8.5a3.5 3.5 0 100 7 3.5 3.5 0 000-7zM12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M19 5l-2 2M7 17l-2 2',
  film: 'M3 7h12v10H3zM15 11l6-4v10l-6-4z',
  camera: 'M4 8h3l2-3h6l2 3h3v11H4zM12 10a3.5 3.5 0 100 7 3.5 3.5 0 000-7z',
  sonar:
    'M12 13a1 1 0 100-2 1 1 0 000 2zM8 16a6 6 0 010-8M16 8a6 6 0 010 8M5 19a10 10 0 010-14M19 5a10 10 0 010 14',
  light: 'M9 18h6M10 21h4M12 3a6 6 0 00-4 10.5c1 1 1 1.500 1 2.500h6c0-1 0-1.500 1-2.500A6 6 0 0012 3z',
  hand: 'M8 12V5.500a1.500 1.500 0 013 0V11M11 11V4a1.500 1.500 0 013 0v7M14 11V5.500a1.500 1.500 0 013 0V14c0 4-2 7-6 7-3 0-4.500-1.500-6-4l-2-3.500c-.6-1.200 1-2.200 2-1.200L8 14',
  auto: 'M4 12a8 8 0 0114-5l2 2M20 4v5h-5M20 12a8 8 0 01-14 5l-2-2M4 20v-5h5',
  up: 'M12 20V5M5 11l7-7 7 7',
  down: 'M12 4v15M5 13l7 7 7-7',
  tool: 'M14 6a4 4 0 015 5L10 20l-5-5 9-9zM5 15l4 4',
  play: 'M7 4l13 8-13 8z',
  pause: 'M7 4v16M17 4v16',
  again: 'M4 12a8 8 0 108-8H6M9 1L6 4l3 3',
  move: 'M12 3v18M3 12h18M9 6l3-3 3 3M9 18l3 3 3-3M6 9l-3 3 3 3M18 9l3 3-3 3',
  minimise: 'M5 18h14',
  maximise: 'M5 5h14v14H5zM5 9h14',
  restore: 'M9 8V4h11v11h-4M4 8h12v12H4z',
  back: 'M20 12H5M11 5l-7 7 7 7',
  search: 'M10.500 4a6.500 6.500 0 100 13 6.500 6.500 0 000-13zM15.500 15.500L21 21',
  person2:
    'M9 4a3.500 3.500 0 100 7 3.500 3.500 0 000-7zM2.500 20c0-4 3-6 6.500-6s6.500 2 6.500 6M16 4.500a3.500 3.500 0 010 6M18 14.500c2 .8 3.500 2.500 3.500 5.500',
  mask: 'M3 7h18v7c0 2-1 3-3 3h-2c-2 0-2-3-4-3s-2 3-4 3H6c-2 0-3-1-3-3zM6 10h3',
  submarine: 'M6 11h10a5 4 0 010 8H6a4 4 0 010-8zM10 11V7h4v4M12 7V4h3M2 12v6M9 15h.01M13 15h.01',
  swimmer: 'M17 7a2 2 0 100 4 2 2 0 000-4zM4 13l5-5 4 4M2 17c2-1.500 4-1.500 6 0s4 1.500 6 0 4-1.500 7 0',
  fish: 'M3 12c3-5 9-6 13-2l5-4v12l-5-4c-4 4-10 3-13-2zM8 11h.01',
  waves: 'M2 8c2-2 4-2 6 0s4 2 6 0 4-2 7 0M2 13c2-2 4-2 6 0s4 2 6 0 4-2 7 0M2 18c2-2 4-2 6 0s4 2 6 0 4-2 7 0',
  care: 'M12 20C5 15 3 12 3 8.500A4.500 4.500 0 0112 7a4.500 4.500 0 019 1.500C21 12 19 15 12 20z',
  puzzle: 'M4 9h4a2.500 2.500 0 115 0h4v4a2.500 2.500 0 110 5v3H4z',
  pencil: 'M4 20l1-5L16 4l4 4L9 19zM13 7l4 4',
  left: 'M9 5L4 10l5 5M4 10h10a6 6 0 016 6v3',
  right: 'M15 5l5 5-5 5M20 10H10a6 6 0 00-6 6v3',
  close: 'M5 5l14 14M19 5L5 19',
  lock: 'M6 11h12v9H6zM8 11V8a4 4 0 018 0v3',
  tick: 'M4 13l5 5L20 6',
  home: 'M3 14h18l-3 6H6zM12 14V3l7 8h-7',
  flask: 'M9 3h6M10 3v7l-6 9c-.500 1 0 2 1 2h14c1 0 1.500-1 1-2l-6-9V3M7 15h10',
  shirt: 'M8 3L3 7l3 4 2-1v11h8V10l2 1 3-4-5-4c-1 3-7 3-8 0z',
  person: 'M12 4a4 4 0 100 8 4 4 0 000-8zM4 21c0-5 4-7 8-7s8 2 8 7',
  view: 'M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12zM12 9a3 3 0 100 6 3 3 0 000-6z',
  speak: 'M4 9v6h4l5 4V5L8 9zM16 8c2 2 2 6 0 8M19 5c4 4 4 10 0 14',
  compass: 'M12 2a10 10 0 100 20 10 10 0 000-20zM15.500 8.500l-2 5-5 2 2-5z',
  print: 'M7 8V3h10v5M7 17H4V8h16v9h-3M7 14h10v7H7z',
  bin: 'M4 7h16M9 7V4h6v3M6 7l1 14h10l1-14',
};
/** Pictures, nearly all from Noto Emoji, that stand in for the line icons when symbol support is on. */
const SYMBOLS = new Set(
  'up down map book flag flask star shirt camera gear speak light hand auto home lock tick print bin person compass pause play again close sonar tool air mask swimmer submarine eyes litter sun night wind storm spring autumn winter captain question bulb size food globe search next medal film view back health partners wreck'.split(
    ' ',
  ),
);
export function Icon({ name, size = 22 }: { name: string; size?: number }) {
  const symbols = useGame((s) => s.settings.symbols);
  if (symbols && SYMBOLS.has(name))
    return (
      <img
        className="icon symbol"
        src={`${import.meta.env.BASE_URL}symbols/${name}.svg`}
        alt=""
        width={Math.max(30, size * 1.3)}
        height={Math.max(30, size * 1.3)}
      />
    );
  return (
    <svg
      className="icon"
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.9"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d={P[name] ?? ''} />
    </svg>
  );
}
