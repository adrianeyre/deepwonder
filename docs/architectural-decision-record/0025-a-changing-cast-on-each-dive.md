# A changing Cast on each Dive

Each Dive shows a selection of its Dive Site's animals, called the Cast, and not all of them. With the new models for version 1.0, the tropical reef has 49 Creatures and new animals. Together they would pass the 60 MB limit and be too much for a tablet to draw. #336 builds it.

## Considered options

- **Every animal on every Dive**: simplest, but too large, and too crowded to look real.
- **Raise the limit for each Dive Site**: a longer wait for children on slow connections, and it does nothing for the frame rate.
- **Fewer new animals**: rejected by the owner.

## Consequences

- An animal that the current Mission needs is always in the Cast, and partners that live together are chosen together.
- Creatures that the Player has not Scanned are more likely to appear.
- The choice varies, but it is never a reward or a nudge, so [ADR 0007](0007-rewards-without-nudges.md) still holds. The game never says that an animal will disappear.
- Offline play has to save a Cast that works without a connection.
- The tropical reef also has a budget for its Cast, `castMB`, which is 21 MB. Its 24 largest animals would pass the limit, and a smaller number of kinds would leave the reef empty on most Dives. With the budget, a Dive shows about 16 kinds, the largest download stays under 60 MB, and every animal is met within 20 Dives. `pnpm cast-sizes` writes what each animal takes to `content/cast-sizes.json`, and `pnpm check:content` fails when that is old.
- `pnpm check:size` counts the narration of pages that wait for their check, so that a Dive Site does not pass its limit on the day that a page opens.
