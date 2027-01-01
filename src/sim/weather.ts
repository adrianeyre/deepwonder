/** What each kind of weather changes. None of it can stop a Dive. */
export interface Conditions {
  /** Height of the waves. */
  wind: number;
  /** How much daylight comes through the clouds. */
  light: number;
  /** Strength of the sunbeams and the ripples of light. */
  rays: number;
  /** Metres each second that a diver drifts. */
  current: number;
  /** Loudness of the waves overhead. */
  sound: number;
}
export const WEATHER: Record<'calm' | 'windy' | 'storm', Conditions> = {
  calm: { wind: 0.25, light: 1, rays: 1, current: 0, sound: 0 },
  windy: { wind: 0.8, light: 0.84, rays: 0.55, current: 0.18, sound: 0.45 },
  storm: { wind: 1.8, light: 0.6, rays: 0.2, current: 0.35, sound: 1 },
};
