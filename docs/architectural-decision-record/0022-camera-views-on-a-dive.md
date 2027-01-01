# Camera views on a Dive

Players choose where they see from on a Dive: first person, behind, side, front or above. First person is still where everybody starts. The owner asked for this once Avatars were planned, because a Player who has made a diver wants to see that diver swim. It replaces the "third person" part of [ADR 0004](0004-first-person-with-a-level-horizon.md). The level horizon from that decision stays.

## How it works

- The view changes the camera and nothing else. Steering, aiming, Scans, photos of a Creature, Air and lights all start from the Player's own position, so no view makes the game easier or harder.
- A ring shows where the Player is aiming. When that place is out of sight, the ring waits near the top.
- The camera never tilts sideways, never leaves the water and never goes through rock or seabed. When there is no room, the Player sees in first person until there is.
- From behind, the camera goes higher while the diver holds the scooter, or their body would hide it.
- With reduced motion, the view changes at once instead of flying round.
- "Play as an animal" and the robot keep their own cameras.

## Considered options

- **First person only**: simplest, but Avatars would be seen only on the Boat.
- **A free camera**: more choice, but easy to lose the way with, and it needs a second set of controls.

## Consequences

- The whole diver and the Submarine's outside are seen on Dives, so both need detail all round and a swimming movement.
- Every new Dive Site has to look right from a few metres outside the Player too. Unit tests check every site for cameras inside rock or seabed.
