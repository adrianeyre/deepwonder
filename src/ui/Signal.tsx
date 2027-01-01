/** Hand signals, drawn as simple gloved hands. The words beside each one say what the hand does. */
const HAND = 'M-9 26c-3-6-5-11-5-17 0-7 4-11 14-11s14 4 14 11c0 6-2 11-5 17z';
const finger = (x: number, y: number, a: number, l: number, w = 6) => (
  <rect
    key={`${x}${a}`}
    x={-w / 2}
    y={-l}
    width={w}
    height={l}
    rx={w / 2}
    transform={`translate(${x} ${y}) rotate(${a})`}
  />
);
const ART: Record<string, React.ReactNode> = {
  ok: (
    <>
      <path d={HAND} />
      {finger(3, 0, 6, 22)}
      {finger(9, 2, 16, 21)}
      {finger(-2, 0, -4, 23)}
      <circle cx="-14" cy="-6" r="8" fill="none" strokeWidth="5.5" className="ring" />
    </>
  ),
  up: (
    <>
      <rect x="-14" y="-2" width="28" height="24" rx="9" />
      {finger(-8, 2, -4, 24, 8)}
    </>
  ),
  down: (
    <g transform="rotate(180 0 6)">
      <rect x="-14" y="-2" width="28" height="24" rx="9" />
      {finger(-8, 2, -4, 24, 8)}
    </g>
  ),
  stop: (
    <>
      <path d={HAND} />
      {[-9, -3, 3, 9].map((x) => finger(x, 2, x / 3, 24))}
      {finger(-12, 10, -48, 15)}
    </>
  ),
  look: (
    <>
      <path d={HAND} />
      {finger(-5, 1, -12, 25)}
      {finger(5, 1, 12, 25)}
      <path d="M-26-22c6-8 14-8 20 0-6 7-14 7-20 0z" className="line" />
    </>
  ),
  problem: (
    <>
      <path d={HAND} transform="rotate(18)" />
      {[-9, -3, 3, 9].map((x) => finger(x, 1, x / 3 + 18, 22))}
      <path d="M-28-6q5-6 0-12M28-6q-5-6 0-12" className="line" />
    </>
  ),
  'low-air': (
    <>
      <rect x="-15" y="-6" width="30" height="26" rx="11" />
      <path d="M-10-26h20M-14-19h28" className="line" />
    </>
  ),
  'buddy-up': (
    <>
      <rect x="-22" y="0" width="18" height="20" rx="7" />
      <rect x="4" y="0" width="18" height="20" rx="7" />
      {finger(-7, 4, 6, 24)}
      {finger(7, 4, -6, 24)}
    </>
  ),
  'turn-around': (
    <>
      <rect x="-13" y="2" width="26" height="22" rx="9" />
      {finger(0, 4, 0, 22)}
      <path d="M-16-14a16 9 0 1128 5M12-9l5-5M12-9l-6-3" className="line" />
    </>
  ),
  'slow-down': (
    <>
      <path d={HAND} transform="rotate(90) scale(1 .8)" />
      <path d="M-14 20v8M0 20v8M14 20v8" className="line" />
    </>
  ),
};
export const Signal = ({ id, size }: { id: string; size: number }) => (
  <svg className="signal" width={size} height={size} viewBox="-34 -34 68 68" aria-hidden="true">
    {ART[id]}
  </svg>
);
