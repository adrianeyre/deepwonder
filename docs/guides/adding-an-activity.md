# Adding an activity

An activity is one of the features in section 9 of the PRD, such as F33, the sorting game. Each has up to three parts:

| Part | File |
|---|---|
| Its name and one-line description | an entry in `content/activity-lists/*.json` |
| Its words, Facts and sources | `content/activities/F33.json` |
| Its page | `src/activities/F33.tsx`, with a default export |

The build fails if a listed activity has no page, or a page is not listed.

## The list entry

```json
{ "id": "F33", "group": "games", "title": { "easy": "…", "full": "…" }, "about": { "easy": "…", "full": "…" } }
```

`group` is one of `ocean`, `body`, `games`, `dives`, `stories`, `care`, `make`, `boat`, `print` or `grownups`.

## Words

Every sentence that a child reads lives in the content file as `{ "easy": "…", "full": "…" }`, and never in the page. Narration and translations are made from those files. `easy` suits ages 5 to 6 and `full` suits ages 7 to 11. A Fact also has `"fact": true` and a `"source"`, which is an id from `content/sources/`. The build checks all of this.

## The page

`src/activities/kit.tsx` has the shared parts:

- `Rounds` asks questions with hints. It can accept other sensible answers.
- `Sort` puts things into groups.
- `Predict` asks for a prediction before showing a result.
- `Story` is a story with choices, and saves its place.
- `Pages` steps through ideas one at a time.
- `Drawing` is an animated picture on a canvas. It slows down with reduced motion. It follows one finger, stylus or mouse at a time, so a resting palm does not draw.
- `Printable` prints its contents on A4 or US Letter.
- `Call` plays a real recording and draws its sound pattern. With `drawn`, the pattern shows before the sound is played.
- `useMade` saves something the Player made, and checks it when it is read back.
- `Facts`, `Fact`, `Pic`, `Good`, `Slider`, `Choice`, `Toggle` and `Button` are the small pieces.

A page receives `data` (its content file), `arg` and `finish`. Call `finish` when the Player has done the main thing. It is recorded once.

## Rules

- No timers, scores to lose, streaks or random rewards. A wrong answer gives a hint.
- Everything works by keyboard, mouse and touch, with targets of at least 44 pixels.
- Nothing is shown by colour or sound alone. Pictures have a description in words.
- Nothing flashes, and movement respects the reduced-motion setting.
- Nothing leaves the device. Text typed by a Player is only ever shown as text.
- Never write "failed", "died" or "game over".
