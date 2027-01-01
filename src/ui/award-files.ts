import type { UpgradeId } from '../game/progress';

/** A Badge or an Upgrade, as its files and its name in ui.json are called. */
export type AwardId = `badge-${string}` | `upgrade-${UpgradeId}`;
/** Its picture, its full model or its light model, all made by "pnpm awards". */
export const awardFile = (id: AwardId, kind: 'webp' | 'lod0.glb' | 'lod1.glb') =>
  `${import.meta.env.BASE_URL}awards/${id}.${kind}`;
