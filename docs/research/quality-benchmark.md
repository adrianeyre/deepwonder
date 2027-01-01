# The quality benchmark

The benchmark is a finished section of the tropical reef with four Creatures: the clownfish, green turtle, manta ray and steephead parrotfish. Later Dive Sites are compared with it.

**The owner has not approved it yet.** When that happens, write the date and the two devices here. Until then, these pictures show what is waiting for approval.

## The scene

`pnpm build:app`, then `pnpm benchmark`, takes the same 16 pictures again, eight on High and eight on Low. They are in [the benchmark folder](benchmark). To compare a change with them, use `pnpm benchmark --out <folder>`. The places never change, but the Creatures move, so those pictures are alike and not identical.

| High | Low |
|---|---|
| ![The reef on High](benchmark/reef-high.webp) | ![The reef on Low](benchmark/reef-low.webp) |
| ![The Submarine's lights at night on High](benchmark/submarine-at-night-high.webp) | ![The Submarine's lights at night on Low](benchmark/submarine-at-night-low.webp) |
| ![A green turtle on High](benchmark/green-turtle-high.webp) | ![A green turtle on Low](benchmark/green-turtle-low.webp) |

## Size

| Part | Size | Limit |
|---|---|---|
| Tropical reef | 34.1 MB | 60 MB |
| First load | 11.3 MB | 15 MB |
| Whole site | 488.7 MB | 800 MB |

The reef has all of its Creatures, so a whole Dive Site fits its limit.

## Frame rate

Measured on 31 December 2026 with `pnpm perf --sites reef`, on an Apple M5 Max at 1440 by 900. **This is much faster than either reference device**, so it shows only that this work did not slow the game down.

| Quality | Before | After | Slowest 1% after |
|---|---|---|---|
| High | 252 fps | 276 fps | 147 fps |
| Medium | 326 fps | 345 fps | 154 fps |
| Low | 440 fps | 430 fps | 233 fps |

The targets of 60 fps on the laptop and 30 fps on the iPad have not been measured. [The device tests](../guides/before-release.md#the-device-tests) say how. If one is missed, record the choice here: fewer Creatures, more hosting or less detail.

### Scenes in activities

Measured on 31 December 2026 with `pnpm perf --activities F73,F118,F159`, on the same Apple M5 Max. The scenes now follow the quality level as a Dive does. Before, the automatic setting always drew them at nearly full detail, even on a slow device.

| Scene | Low | Medium | High |
|---|---|---|---|
| Baitball (F73) | 738 fps | 526 fps | 604 fps |
| Jellyfish bloom (F118) | 618 fps | 638 fps | 582 fps |
| Shoal steering (F159) | 594 fps | 555 fps | 568 fps |

This Mac is so fast that the levels hardly differ, so these say nothing about the reference devices either. On a sharp screen, Low draws about a fifth of the pixels that the automatic setting used to. The sardine run in winter averaged 301 fps, with its slowest 1% at 164 fps.

## The corals

These groups all grow on the Great Barrier Reef. Each model shows the form of its group. A coral cannot be identified to its species from its shape alone, so an expert has not confirmed them.

| Kind in the game | Group |
|---|---|
| `staghorn`, `staghorn2` | Staghorn coral, *Acropora* |
| `table` | Table coral, *Acropora hyacinthus* |
| `brain` | Brain corals, family Merulinidae |
| `pavona` | Leaf coral, *Pavona* |
| `organpipe` | Organ pipe coral, *Tubipora musica* |
| `soft` | Soft coral, *Dendronephthya* |
| `fan` | Sea fan, a gorgonian |

Corals gather on the raised rock, and seagrass grows on the sand between.
