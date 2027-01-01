import type { ReactNode } from 'react';

/** The page is one folder down from the pictures. */
export const picture = (id: string) => `../thumbs/${id}.webp`;

export const Creature = ({ id, className = '' }: { id: string; className?: string }) => (
  <img className={`sea-life ${className}`} src={picture(id)} alt="" width={480} height={360} />
);

/** The gauges of a Dive, drawn as they are in the game. */
export const Gauges = ({ children }: { children: ReactNode }) => <div className="gauges">{children}</div>;
export const Gauge = ({ label, children }: { label: string; children: ReactNode }) => (
  <div className="gauge">
    <span className="gauge-label">{label}</span>
    {children}
  </div>
);
/** The clock of the game counts in metres, with a comma after thousands. */
export const metres = (n: number) => `${Math.round(n).toLocaleString('en-GB')} m`;
