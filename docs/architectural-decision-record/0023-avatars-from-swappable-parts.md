# Avatars are built from swappable parts on one skeleton

An Avatar has to look realistic, suit a wide range of children and allow a huge number of combinations. Each part is a separate file made for one shared skeleton. The body and most hairstyles come from MakeHuman, whose assets are CC0. Clothes and gear are modelled in Blender by scripts in `tools/avatar`, which fit them to that body. `pnpm avatar` builds everything.

## How it works

- **Bodies and faces** are stored in every part as differences from one body and face. The game applies the chosen ones once, when it builds the Avatar.
- **Colours** belong to named areas of a part, such as main, second and trim. The game sets them, so no colour needs its own file.
- **Close-up surfaces**, such as wetsuit cloth and knitting, come from one shared picture.
- **The game joins the parts** into a few draws and hides what is covered: skin under clothes, and hair under hats and mask straps.
- **Safety:** only the head, hands, forearms and lower legs are exported as skin. No file holds an unclothed body.

## Considered options

- **One finished model for each look**: the best control over each, but far too many files.
- **Buying a character system**: licences rarely allow the source files to be shared again, which ADR 0009 requires.
- **Coloured simple shapes**, as before: small and quick, but not the realism that ADR 0015 asks for.

## Consequences

- A new garment works with every body and face at once, but its fit has to be checked on the slimmest and the broadest.
- Garments share surfaces instead of having their own large textures. [The findings](../research/avatars.md) say where this falls short of the 4K target.
- Changing the skeleton means building every part again.
- Avatars are seen on the Boat, on Dives and, as hands, sleeves and fins, in first person, so all sides need detail.
