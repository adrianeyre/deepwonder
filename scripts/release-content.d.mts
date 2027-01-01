export const SHOWN: string;
export const PREVIEW: boolean;
export const ROBOTS: string;
export const DIST: string;
export function upTo(release: string | null | undefined): boolean;
export function waiting(): string[];
export function counts(): { sites: number; creatures: number };
