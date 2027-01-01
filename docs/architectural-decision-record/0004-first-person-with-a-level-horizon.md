# First person, with a horizon that stays level

> [ADR 0022](0022-camera-views-on-a-dive.md) adds other camera views. First person is still the start, and the horizon still stays level.

Players see through a dive mask or the Submarine's glass dome, and the view always stays upright and levels itself. First person suits photography and Scans and avoids animating a detailed diver. A level horizon stops younger children from getting lost or feeling sick.

## Considered options

- **Third person**: shows off a customised diver, but hides Creatures behind it and needs many more animations.
- **Free rotation in every direction**: more realistic, but disorienting for a seven-year-old.

## Consequences

- Players cannot swim upside down or roll.
- Customisation focuses on what is visible in first person: gloves, fins and the Submarine. The whole diver appears only on the Boat.
- "Play as an animal" is the one exception and needs its own third-person camera.
