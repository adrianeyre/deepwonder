# Testing

| Command | What it checks |
|---|---|
| `pnpm verify` | Types, lint, format, unit tests and content, all at once |
| `pnpm build:app` | Makes the site in `dist`, with the worker for offline play. |
| `pnpm check:size` | First load, each Dive Site and the whole site against their limits, and that the build holds only static files |
| `pnpm test:later` | The same unit tests with the page of every Creature open, even one that nobody has checked. It also finds each of them on the guided autopilot, within a few Dives |
| `pnpm test:e2e` | The build in Chromium, and the core loop on a tablet screen, in Firefox and in WebKit. Run `pnpm build:app` first |
| `pnpm perf` | Frame rates in every Dive Site that Players see, on the machine that runs it, compared with the last run there. |
| `pnpm perf --season winter --sites sardinerun` | The sardine run with its shoal, which is there only in winter |
| `pnpm perf --activities F73,F118,F159` | The same for activities with a 3D scene |
| `pnpm perf --activities boat,locker` | The Avatar, on the Boat and in its editor |
| `pnpm avatar:trial` | Nothing by itself. It takes the pictures of [the Avatar trial](../research/avatars.md) again |
| `pnpm perf --minutes 30 --sites reef` | Whether a long Dive slows down or uses more and more memory |
| `pnpm perf --quality auto` | The same at the quality that the game picks for the machine, which is what the targets in the product document are measured at |
| `pnpm benchmark` | Nothing by itself. It takes the pictures of [the quality benchmark](../research/quality-benchmark.md) again |
| `pnpm review` | Nothing by itself. It opens a private page where the owner approves the look and the sound, saved in `docs/research/owner-review.json` |
| `pnpm check:release` | As `check:content`, and also fails until a person has checked every Creature, or when the water safety advice was last checked more than 30 days ago |

The first load counts what the first screen needs. After that, the game quietly saves about 27 MB for offline play.

With `CI=1`, the browser tests draw the sea only every four seconds, because the machines in CI have no graphics card. Everything else runs at full speed.

Tests never play sound out loud: Chromium runs muted, and the others have no volume.

## On an iPad or a phone

Run `pnpm build:app`, then `pnpm preview --host`. Open the address it prints on the device, on the same network. Add `#perf` to the address to see the frame rate on the screen during a Dive. **Run test route** then swims the same way round the reef each time, measures 30 seconds and compares the result with the last one on that device. The result stays on the device.

A scene in an activity shows its own frame rate in its corner, with the slowest hundredth, the level that the game picked and how many seconds were measured. It starts again when the level changes, so read it once it has counted at least 15 seconds.

Offline play and the VR view need HTTPS, so test those on the published site.

The build from any pull request can also be downloaded from its CI run, as the artifact called `site`. Unzip it into `dist`, then run `pnpm preview --host`.

On the iPad, check that the stick moves while another finger looks around, that a tap swims there, and that every button is easy to press. To try the game with children, follow the [play test guide](play-test.md).

## What the browser tests cover

- A new Player dives, Scans, reads the Logbook, closes the browser and finds everything still there.
- Settings changed during a Dive work at once, the voice can pause in the middle of a line, and losing the 3D graphics loses no progress.
- Every page of the Logbook is reached by keyboard, passes the accessibility rules and can be read aloud, including the hints for Creatures not found yet. The reading level changes the page that is open, and captions follow the chosen size.
- Every Dive Site and every activity opens with no error in the page and no request to another site.
- The 12 Boat Lab activities each work as their acceptance criteria say, including printing on A4 and US Letter.
- The Avatar editor: ready-made Avatars, undo, keyboard only, locked items, photos and Submarine cabins.
- Hidden Places: the treasure hunt chart, the scooter's notice, the Logbook's Shipwrecks page, holograms, the robotic arm, pass-and-play and bedtime mode.
- Creature Senses: a migration carries on after the browser is closed, a pair found in Symbiosis pairs stays in the Logbook, and Sonar marks the hidden shape with a label as well as a colour.
- Deep Time: the vents open only to the Submarine with a 4,000 m Depth Rating, the Captain explains both places, and the prehistoric sea is labelled as a reconstruction wherever it appears.
- Dive School: the kit check, each course and its directions in words, the seabed map kept part way, the ballast puzzle, hints for repairs, sailing with reduced motion, and the gull's sounds and movements.
- Great Gatherings: a day and a night in the research station, the walk up to the penguins, the octopus puzzle with its hints, the baitball in Calm Mode, the coral spawning Dive, eight kinds of plankton, results in words, and a track that says it is not live.
- Ocean Studio: a clip filmed on a Dive becomes a film that only a Grown-up can save, sea music keeps every piece, each ocean job can be finished, sums show their working, the scale model has no labels that overlap, a reserve runs for 20 years, pledge cards fill two pages of A4 and US Letter, a class link reaches a deep Creature without changing any progress, and an event can be replayed in the wrong month.
- New Horizons: the Arctic and Galápagos explain themselves on arrival, the Expedition has its own vessel, and each of the ten activities works as its acceptance criteria say, including printing on A4 and US Letter.
- Living Machines, Puzzles and Making, and Stories and Shore: the jellyfish bloom, steering a shoal, sea legends, water safety, a whole family challenge for two and for four people, and every experiment, lesson plan and craft printed on A4 and US Letter.
- Every page and activity passes the automated WCAG 2.2 AA rules, and fits a phone.
- A visited Dive Site works with no connection.
- The footer, its windows, the dropdown lists, zooming, and looking around at the surface.
- Captions and messages never cover the buttons they appear near, the top of a Dive fits a tablet and a phone, activities can be filtered, a photo is deleted only after a second answer, and the buttons that start a Dive stay in sight.
- Windows can be moved, resized, made small and made big, by mouse and by keyboard, and are the same after a reload.
- The ordinary web pages pass the same rules and fit a phone. The moving pictures on "How it works" can be stopped, stay still with reduced motion, and are described in words.
- Every page in the sitemap has its own title, description and sharing picture, and every icon has its stated size.
- Choosing the time, weather and season, and the activities of Changing Seas.
- Keyboard only, one switch, touch and unplugging a gamepad.
- Swimming to a tapped place by mouse and by touch, a Scan made only by tapping, and touch targets of at least 44 by 44 pixels that nothing covers during a Dive.
- Open to Everyone: the core loop with one button, one switch reaching every button of every page, a gamepad in the menus and on a Dive, changing its buttons, quiet mode measured against ordinary sound, pictures through the core loop, the practice pool changing no progress, only the chosen language's voice being kept, a phone, and a headset. No real headset has been used.

The gamepad in these tests is a pretend one, and the headset is [the emulator that Meta publishes](https://github.com/meta-quest/immersive-web-emulation-runtime). They show that the right things happen, not how it feels.

Automated rules find only some accessibility problems. The checks that need a person are in [before-release.md](before-release.md).
