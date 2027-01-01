# Joints for animals with limbs

Animals with legs, wings, flippers or arms get a skeleton with joints. Most fish and other animals without limbs keep the current method, where the game bends the whole body. A polar bear cannot walk, or a booby fly, convincingly without joints. The trial of 10 animals in #333 has to prove this before other models use it.

## Considered options

- **Bend every body, as today**: small files and no animation work, but legs and wings look wrong.
- **A skeleton for every animal**: one method for everything, but it adds work and size to hundreds of fish that already swim well.

## Consequences

- The game has two ways of moving an animal, and both have to work with every detail level.
- Existing Creatures with limbs get joints when they are made again. The others keep working as they are.
- Movement still follows real footage, and files grow by the size of the skeleton and its animations.
- The joints are a few numbers in the model file, and the game works out each beat from them. So there are no animation files, and a joint adds almost nothing to the size. [The guide](../guides/adding-a-model.md) explains how to make them. The first animals to use them came with batches 5 to 14, before #333 was approved.
