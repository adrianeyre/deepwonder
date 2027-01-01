import { awardFile, type AwardId } from './award-files';

/** The picture of a Badge or an Upgrade. It is grey and faint until the Player has it. */
export const AwardPicture = ({ id, have = true, size }: { id: AwardId; have?: boolean; size: number }) => (
  <img
    className={have ? 'award' : 'award dull'}
    src={awardFile(id, 'webp')}
    alt=""
    loading="lazy"
    width={size}
    height={size}
  />
);
