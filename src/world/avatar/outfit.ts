import { colourOf, PATTERNS, type AvatarLook, type Worn } from '../../game/avatar';

/** One model that the Avatar wears, and the colours it takes. */
export interface Item {
  /** The file, without its detail level: `avatar/<name>.lod0.glb`. */
  name: string;
  main: string;
  accent: string;
  /** Where it comes in `PATTERNS`. 0 is plain. */
  pattern: number;
  /** Moulded to the head, so that a hat or a mask strap fits over it. */
  tuck?: boolean;
  /** Held in the left hand, because the right arm has no hand. */
  left?: boolean;
  /** Cloth or skin that ends above a prosthetic. `drop` leaves out the whole right side. */
  arm?: 'end' | 'drop';
  leg?: 'end' | 'drop';
  /** Only the sleeves, or only what is below the chest. */
  only?: 'arms' | 'legs';
  /** Tucked into the neck of a wetsuit. */
  neck?: boolean;
  /** A head whose ears lie flat, because a hijab goes over them. */
  flat?: boolean;
  /** Worn on top of a hijab, and so a little further out. */
  over?: boolean;
  /** Its collar is left out, because a hijab lies over it. */
  collarless?: boolean;
}
export type Wear = 'boat' | 'dive';
/** `arms` and `legs` are what a diver can see of themselves, with no head and nothing on their back. */
export type View = 'all' | 'arms' | 'legs';

const TRIM = '#23292d';
const plain = (name: string, main = TRIM, accent = TRIM): Item => ({ name, main, accent, pattern: 0 });

/** What stays behind: a snorkeller carries no tank, and hands that hold the scooter carry no torch. */
export type Without = 'tank' | 'torch';

/** Every model that one look needs, for the Boat or for a Dive. Any mix of choices gives a complete Avatar. */
export function outfit(
  look: AvatarLook,
  wear: Wear,
  view: View = 'all',
  without: readonly Without[] = [],
): Item[] {
  const dive = wear === 'dive';
  const worn = (kind: string, w: Worn, more: Partial<Item> = {}): Item => ({
    name: `${kind}-${w.id}`,
    main: colourOf(w.main),
    accent: colourOf(w.accent),
    pattern: Math.max(0, PATTERNS.indexOf(w.pattern)),
    ...more,
  });
  const aid = colourOf(look.aidColour);
  const skin = colourOf(look.skin);
  const hair = colourOf(look.hairColour);
  const arm = look.arm !== 'none';
  const leg = look.leg !== 'none';
  const hijab = look.cover.id === 'hijab';
  const items: Item[] = [];
  const bare = (part: string) => {
    items.push(plain(`skin-${part}-l`, skin));
    if (!(part === 'shin' ? leg : arm)) items.push(plain(`skin-${part}-r`, skin));
  };

  if (view === 'all') {
    // A hooded wetsuit covers the hair and ears of everybody who wears it.
    const hood = dive && look.suit.id === 'hooded';
    items.push(
      { ...plain('skin-head', skin), flat: hijab && !hood },
      plain('eyes'),
      plain('brows', hair),
      plain('lashes'),
    );
    if (!hood) {
      if (look.cover.id !== 'none') items.push(worn('cover', look.cover, { tuck: true, neck: dive }));
      else if (look.hair !== 'none')
        items.push({ ...plain(`hair-${look.hair}`, hair), tuck: true, neck: dive });
      if (look.hearing !== 'none') items.push({ ...plain(`hearing-${look.hearing}`, aid), over: hijab });
      if (look.cochlear)
        // A hat goes over the coil of the implant.
        items.push({ ...plain('cochlear', aid), over: hijab && (dive || look.hat.id === 'none') });
    }
    // A diving mask goes where glasses go, so real divers have lenses made for the mask.
    if (dive) {
      items.push(worn('mask', look.mask));
      if (!without.includes('tank')) items.push(worn('tank', look.tank));
    } else {
      if (look.glasses.id !== 'none') items.push(worn('glasses', look.glasses));
      if (look.hat.id !== 'none') items.push(worn('hat', look.hat));
    }
  }
  const arms = view !== 'legs';
  const legs = view !== 'arms';
  if (dive) {
    items.push(
      worn('suit', look.suit, {
        arm: arm ? 'end' : undefined,
        leg: leg ? 'end' : undefined,
        only: view === 'all' ? undefined : view,
      }),
    );
    if (arms) {
      if (look.suit.id === 'shorty') bare('forearm');
      if (look.gloves.id === 'fingerless' || look.suit.id === 'shorty') bare('hand');
      items.push(worn('gloves', look.gloves, { arm: arm ? 'drop' : undefined }));
      if (!without.includes('torch')) items.push(worn('torch', look.torch, { left: look.arm === 'swim' }));
    }
    if (legs) {
      if (look.suit.id === 'shorty') bare('shin');
      items.push(
        { ...plain('boots'), leg: leg ? 'drop' : undefined },
        worn('fins', look.fins, { leg: look.leg === 'blade' ? 'drop' : undefined }),
      );
    }
  } else {
    bare('hand');
    items.push(
      worn('jacket', look.jacket, {
        arm: arm ? 'end' : undefined,
        collarless: hijab,
      }),
      { ...plain('trousers', '#3b5876'), leg: leg ? 'end' : undefined },
      { ...plain('shoes', '#dcdacf', '#3d474f'), leg: leg ? 'drop' : undefined },
    );
    if (look.chair !== 'none') items.push(plain(`chair-${look.chair}`, aid));
  }
  if (arm && arms) items.push(plain(`arm-${look.arm}`, aid, '#3d474f'));
  if (leg && legs) items.push(plain(`leg-${look.leg}`, aid));
  return items;
}

/** The pictures that a look needs besides its models. */
export const picturesFor = (look: AvatarLook, level: number) => [
  'fabric.webp',
  'eyes.webp',
  'brows.webp',
  'lashes.webp',
  `skin.lod${level}.webp`,
  ...(look.hair === 'none' ? [] : [`hair-${look.hair}.lod${level}.webp`]),
];
/** Every file that a look needs, on the Boat and on a Dive, for playing without a connection. */
export const filesFor = (look: AvatarLook, levels: number[]) => [
  ...new Set(
    levels.flatMap((level) =>
      [
        ...[...outfit(look, 'boat'), ...outfit(look, 'dive')].map((i) => `${i.name}.lod${level}.glb`),
        ...picturesFor(look, level),
      ].map((f) => `avatar/${f}`),
    ),
  ),
];
