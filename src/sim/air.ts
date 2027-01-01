/** About ten minutes of air. Reaching the end only ever starts a Gentle Return. */
export const AIR_SECONDS = 600;
export const AIR_FRIENDLY = 0.35;
export const AIR_LOW = 0.18;
/** The Gentle Return starts with this much left, which always leaves time for a safety stop. */
export const AIR_RETURN = 0.1;

export type AirNotice = 'half' | 'low' | 'return';

export function breathe(air: number, dt: number, unlimited: boolean) {
  return unlimited ? air : Math.max(0, air - dt / AIR_SECONDS);
}
/** The notice to give when the air level passes from one value to another. */
export function airNotice(before: number, after: number): AirNotice | null {
  if (before > AIR_RETURN && after <= AIR_RETURN) return 'return';
  if (before > AIR_LOW && after <= AIR_LOW) return 'low';
  if (before > AIR_FRIENDLY && after <= AIR_FRIENDLY) return 'half';
  return null;
}
