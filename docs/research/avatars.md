# The Avatar's models

This records the trial of realistic, swappable parts that task #286 asks for, and the full set that was built from it for #288, #289 and #290.

**The owner approved the trial pictures and these findings on 31 December 2026.** #286 asked for that before the full set was built. The full set was built first, so that everything could go into one pull request.

## The trial against its criteria

| Criterion of #286 | State |
|---|---|
| The trial set: one body and face, two hairstyles, two wetsuits, one jacket, one mask, one pair of fins, one prosthetic leg and one wheelchair, on one skeleton | Done. A test checks that every part uses the skeleton |
| No gaps or clipping when standing, sitting and waving | Done for the trial set, checked by eye in the pictures below |
| Skin and hair change colour without another model | Done. See the last picture of each set |
| A wheelchair and a prosthetic limb on the same skeleton | Done |
| Sources and licences | Done |
| 4K masters for face, body and wetsuits | **Not met for skin**, which is 2K. The owner accepted that in rule A2 |
| It looks real beside photographs | Approved by the owner on 31 December 2026, on High and on Low |
| Download size on both reference devices | Measured as files, which are the same on every device |
| Frame rate on both reference devices | **Not measured.** They have to be borrowed first |
| The owner approves the pictures and these findings | Approved on 31 December 2026, after the full set was built and not before it |

## Pictures

The trial set. `pnpm avatar:trial` takes these again after `pnpm build:app`.

| On High | On Low |
|---|---|
| ![The trial set on High](avatar/trial-high.webp) | ![The trial set on Low](avatar/trial-low.webp) |

The full set:

| On the Boat, on High: standing, waving and sitting | On a Dive, on High |
|---|---|
| ![Six Avatars in Boat clothes](avatar/boat.webp) | ![Avatars in dive gear](avatar/dive.webp) |

| Faces on High | The same faces on Low |
|---|---|
| ![Three faces on High](avatar/close-high.webp) | ![Three faces on Low](avatar/close-low.webp) |

## Result

- One skeleton carries every body, face, garment, prosthetic and wheelchair. Parts are swapped by loading a different file.
- Four body shapes and eight faces are stored as differences from one body, so every part fits all 32 combinations without its own copies.
- Skin, hair and clothes change colour without another model. Patterns are drawn by the game.
- Only the head, hands, forearms and lower legs exist as skin. There is no unclothed body in the game, and the rest of the source skin picture is painted over before it is published.
- [ADR 0023](../architectural-decision-record/0023-avatars-from-swappable-parts.md) explains how the parts fit together.

## The set

4 bodies, 8 faces, 12 hairstyles, 4 head coverings, 4 glasses, 2 hearing aids, 1 cochlear implant, 2 prosthetic arms, 2 prosthetic legs, 2 wheelchairs, 6 wetsuits, 5 masks, 5 pairs of fins, 4 pairs of gloves, 3 tanks, 3 torches, 6 hats, 6 jackets and 1 patch that takes any Badge.

## Sources and licences

| Part | Author | Licence |
|---|---|---|
| Body, faces, skin, eyes, brows, lashes and 8 hairstyles | MakeHuman Community | CC0 |
| Blunt bob with bangs | MargaretToigo | CC0 |
| Braided rows, puffs and curly hair | Elvaerwyn | CC BY |
| Clothes, dive gear, hats and head coverings | deepwonder, fitted to the MakeHuman body | CC0 |
| Prosthetics, wheelchairs, aids, tanks and torches | deepwonder | Project-made |

Every file is listed in `content/assets.json`, which makes the credits page. Download addresses and checksums are in `tools/avatar/sources.json`. The body model's own address is the current state of a repository, so it has no checksum.

**For the owner to accept:** the three hairstyles by Elvaerwyn say "CC-BY" and give no version number.

## Textures

The tasks ask for masters with 4K textures for faces, bodies and wetsuits, and 2K for smaller items. The skin falls short, because the free source has nothing larger. The owner has accepted 2K for it, in rule A2 of [section 11 of the product document](../product-requirements-document/deepwonder-prd.md#11-visual-quality-and-assets).

| Surface | Master | What the game loads |
|---|---|---|
| Skin colour | **2K. The free source has nothing larger** | 2K, 1K or 512 pixels |
| Close-up skin and wetsuit cloth | 4K, made for this project | 512 pixels, repeated across the surface |
| Other cloth, rubber, metal and plastic | 2K, made for this project | 512 pixels, repeated across the surface |
| Hair | 2K | 1K, 512 or 256 pixels |

Garments have no picture of their own. Their shape, seams and panels are in the model, their colour is chosen by the Player, and their weave comes from the shared surfaces. This keeps the files small and lets every colour and pattern work on every item. A 4K skin would have to be painted or bought.

## Size

Everything together is 26.2 MB, in three detail levels. A device downloads only what its Avatar wears, at the level it uses.

| What | High | Medium | Low |
|---|---|---|---|
| The trial set (one body, two hairstyles, two wetsuits, one jacket, one mask, one pair of fins, one leg, one wheelchair) | 3.7 MB | 2.2 MB | 1.6 MB |
| The starter Avatar, for the Boat and a Dive | 3.2 MB | 2.1 MB | 1.5 MB |
| An Avatar wearing almost everything | 4.0 MB | 2.5 MB | 1.7 MB |

Those are the sizes of files on disk. The full set was built, so its size is measured and not estimated.

**Size budget**, for any part added later:

| Part | High | Low |
|---|---|---|
| Wetsuit or jacket | 0.55 MB, 30,000 triangles | 0.1 MB, 2,200 triangles |
| Hairstyle, with its texture | 0.7 MB, 16,000 triangles | 0.2 MB, 4,300 triangles |
| Wheelchair, tank, trousers or head covering | 0.25 MB, 14,000 triangles | 0.1 MB, 1,500 triangles |
| Anything smaller | 0.2 MB, 9,000 triangles | 0.05 MB, 1,100 triangles |
| One whole Avatar | 5 MB | 2 MB |

`pnpm check:size` counts the starter Avatar on High in the first load.

## Frame rate

**Not measured on the reference laptop and iPad.** [Section 13 of the product document](../product-requirements-document/deepwonder-prd.md#13-non-functional-requirements) names both, but they have to be borrowed first. Then `pnpm perf --quality auto --activities boat,locker,locker-sub` measures the laptop, and [the device tests](../guides/before-release.md#the-device-tests) cover the iPad. On an Apple M5 Max, a browser with no frame limit counted more than 400 frames a second on the Boat and on a reef Dive, at every quality level, in first person and from behind. That machine is far faster than either reference device, so it shows only that nothing is badly wrong.

The Boat and the editor were measured on the same computer on 31 December 2026 with `pnpm perf --activities boat,locker,locker-sub`, using the starter Avatar. It has the same limit: these are not results for the reference devices.

| Page | High | Automatic |
|---|---|---|
| The Boat | 801 fps, slowest 1% 385 fps | 811 fps, slowest 1% 385 fps |
| The editor, Avatar | 828 fps, slowest 1% 400 fps | 836 fps, slowest 1% 400 fps |
| The editor, Submarine and cabin | 581 fps, slowest 1% 204 fps | 583 fps, slowest 1% 204 fps |

On automatic quality, the editor draws less sharply when a device misses its target, as a Dive does. Photos are always sharp.

An Avatar is joined into at most 8 draws, whatever it wears.

## What was learned

- Garments have to be fitted to the body by the same rules that shape the body. Fitting them by hand to one body left gaps on the others.
- Skin under clothes is removed and not hidden, or it pokes through when the Avatar moves.
- The rim of a prosthetic's socket has to bend with the knee or elbow. When it was fixed to the shin, it stood up as an empty cup on a seated Avatar.
- Hair that is partly see-through must not make the canvas see-through too. That showed the page behind as pale dots along the edges of the bob and the afro.
- A hijab goes over the collar, the ears and the top of the jacket. The game leaves out the collar, lays the ears flat and rests hearing aids on the cloth. The hijab ends above the Badge patch.
- Hair under hats, head coverings and mask straps is pressed towards the skull by the game. This avoids a separate model for every pair.
- Thin edges such as hems fold when a model is simplified, unless the direction of the surface is counted too.

## Weak points

- The afro is short and looks coarse from close by. The free sources have no larger one.
- Loose curls and the bob fall over one eye.
- Swept-back and side-parted hair looks thin at the front under a mask.
- Faces have one expression. They do not blink, smile or talk.
- Pictures were checked by eye for every hairstyle and covering with every hat, for every covering with every jacket and a patch, and for every jacket in both wheelchairs. The starter mask was checked with every hairstyle and covering. Not every possible combination was looked at.
