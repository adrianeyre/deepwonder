/** Drawn people for the stories and jobs. */
export interface Look {
  skin: string;
  hair: string;
  style: string;
  top: string;
  extra?: string;
}
export function Face({ p, size = 120, label }: { p: Look; size?: number; label?: string }) {
  const { skin, hair, style, top, extra } = p;
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 120 120"
      role={label ? 'img' : undefined}
      aria-label={label}
      aria-hidden={label ? undefined : true}
    >
      <circle cx="60" cy="60" r="58" fill="#bfe0e8" />
      <path d="M18 112c3-24 20-32 42-32s39 8 42 32a58 58 0 01-84 0z" fill={top} />
      <path d="M46 70h28v14c-4 8-24 8-28 0z" fill={skin} />
      <path d="M46 78c8 6 20 6 28 0v4c-6 8-22 8-28 0z" fill="#000" opacity=".14" />
      {style === 'braids' && (
        <path d="M32 50c-4 22-2 38 2 50h9V50zM88 50c4 22 2 38-2 50h-9V50z" fill={hair} />
      )}
      {style === 'long' && <path d="M30 52c-3 20-1 34 3 42h54c4-8 6-22 3-42z" fill={hair} />}
      {style === 'scarf' && <path d="M27 54c-2 26 8 42 33 42s35-16 33-42z" fill={hair} />}
      <ellipse cx="60" cy="52" rx="25" ry="29" fill={skin} />
      <circle cx="35" cy="54" r="5" fill={skin} />
      <circle cx="85" cy="54" r="5" fill={skin} />
      {style === 'curly' &&
        [34, 44, 55, 66, 77, 86].map((x, i) => (
          <circle key={x} cx={x} cy={i === 0 || i === 5 ? 38 : 27} r="11" fill={hair} />
        ))}
      {style === 'braids' && (
        <path d="M33 48c0-22 12-28 27-28s27 6 27 28c-8-6-14-14-27-14s-19 8-27 14z" fill={hair} />
      )}
      {style === 'long' && (
        <path d="M32 54c-2-26 12-34 28-34s30 8 28 34c-6-8-10-18-20-20-8 8-26 8-36 20z" fill={hair} />
      )}
      {style === 'short' && (
        <path
          d="M34 48c-2-22 12-28 26-28s28 6 26 28c-4-6-6-12-10-14-10 2-24 2-32 0-4 2-6 8-10 14z"
          fill={hair}
        />
      )}
      {style === 'scarf' && (
        <path d="M31 56c-3-28 12-38 29-38s32 10 29 38c-3-12-10-20-29-20s-26 8-29 20z" fill={hair} />
      )}
      {style === 'cap' && (
        <path d="M32 40c0-16 12-24 28-24s28 8 28 24z" fill="#fff" stroke="#c8c2b2" strokeWidth="2" />
      )}
      {style === 'cap' && <rect x="31" y="36" width="58" height="8" rx="4" fill="#e6e0d2" />}
      {extra === 'beard' && (
        <path d="M36 58c0 20 10 27 24 27s24-7 24-27c-4 6-10 8-24 8s-20-2-24-8z" fill={hair} />
      )}
      <circle cx="50" cy="52" r="3.200" fill="#1c1c1c" />
      <circle cx="70" cy="52" r="3.200" fill="#1c1c1c" />
      <path
        d="M44 44c3-3 8-3 11-1M65 43c3-2 8-2 11 1"
        stroke={hair === '#fff' ? '#555' : hair}
        strokeWidth="2.600"
        fill="none"
        strokeLinecap="round"
      />
      <path d="M60 54l-2 7h4" stroke="#000" opacity=".3" strokeWidth="1.800" fill="none" />
      <path
        d="M51 67c5 6 13 6 18 0"
        stroke={extra === 'beard' ? '#fff' : '#7a2f25'}
        strokeWidth="2.800"
        fill="none"
        strokeLinecap="round"
      />
      {extra === 'glasses' && (
        <g stroke="#22333b" strokeWidth="2.400" fill="none">
          <circle cx="50" cy="52" r="9" />
          <circle cx="70" cy="52" r="9" />
          <path d="M59 52h2M41 51l-6-1M79 51l6-1" />
        </g>
      )}
      {extra === 'hearing' && (
        <path d="M88 48c7 0 8 10 2 14" stroke="#f2b632" strokeWidth="4" fill="none" strokeLinecap="round" />
      )}
      {extra === 'chair' && (
        <path
          d="M14 116V92a6 6 0 0112 0M106 116V92a6 6 0 00-12 0"
          stroke="#22333b"
          strokeWidth="6"
          fill="none"
          strokeLinecap="round"
        />
      )}
    </svg>
  );
}
