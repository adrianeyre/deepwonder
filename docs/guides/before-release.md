# The release, and what only a person can do

The game is built. What is left needs people, permission or a physical device, so none of it is marked as done. The [product document](../product-requirements-document/deepwonder-prd.md#16-assumptions-and-open-items) has the owner's decisions.

Version 1.0 now waits for [500 new models](../research/new-models.md) and has all 198 features and 19 Dive Sites, with about 267 Creatures. There are no separate releases at this stage. Epic #332 has that work.

**Nothing is released while `hold` is `true` in `content/release.json`**, even once the repository is public. Set it to `false` only when #332 is closed: the next merge to main then releases version 1.0.0. Until the checks below are done, the site says that it is a preview and asks search engines to stay away.

## For version 1.0

Anything that fails is fixed and checked again. The steps after the first can be done in any order, except the last.

| Step | What | Tasks |
|---|---|---|
| 1 | **Make the repository public**, so that CI can run for free. Nothing is released yet. See [the account steps](#the-account-steps). When the new models are finished, set `hold` to `false` to release version 1.0.0 | #29, #79 |
| 2 | **Approve the look and the sound.** Run `pnpm review`. It shows the first 24 Creatures and all the Supporting Life beside photographs, every Dive Site and the Avatar, and plays the names of all 117, a line for every difficult word, all the safety advice and a sample from everywhere else. Dive at the first three Dive Sites in the game too. The owner has approved [the Avatar trial](../research/avatars.md) (#286). Correct a wrong name in `content/pronunciation.json` | #37 to #41, #43, #55, #66 to #68, #81 to #104, #286 to #292, #344 to #353 |
| 3 | **Borrow the laptop and iPad** named in [section 13](../product-requirements-document/deepwonder-prd.md#13-non-functional-requirements), and write in the laptop's exact model. Then do [the device tests](#the-device-tests) | #80 |
| 4 | **Do the accessibility review** with [its script](accessibility-review.md) | #51, #72 |
| 5 | **Hold the play test** with [its guide](play-test.md), which says what has to pass | #20, #22, #36, #64 |
| 6 | **Find the person who checks the Facts**, with [the message](finding-reviewers.md). `pnpm facts` makes one page of everything to check, with its sources. Give them [the doubtful ones](../research/fact-check.md) first. Their sign-off goes in `content/reviews.json`, as [the content guide](adding-creature-content.md) explains. If nobody has agreed by 28 January 2027, the owner checks the Facts, and the game says that no expert has reviewed them | #65, #71, #163 |
| 7 | **Ask a blind or partially sighted person** to play, with the same page of messages. Nothing waits for this | F191 |
| 8 | **Read the policies** in `content/policies.json`. They speak for the owner, and are not legal advice | #79 |
| 9 | **Publish the site**, and test it on the laptop, the iPad and a real phone, including offline | #24, #79, #80 |
| 10 | **End the preview** by setting `preview` to `false` in `content/release.json`. That removes the label and lets search engines in. Then add the site to Google Search Console and Bing Webmaster Tools, with `sitemap.xml` | #80 |

## More checks for version 1.0

Everything is in release 1.0, so these are part of it too. Until they are done, the site stays a preview.

| What | Tasks |
|---|---|
| Watch children use the Avatar editor | #129 |
| Check the rescue, sting and water safety advice against the latest official guidance, and change `checkedOn` and `checked` in `content/activities/F185.json` | F49, F118, F185 |
| Try the VR view on a real headset, by somebody who has one. It should hold at least 72 frames a second, and hopping and turning should feel comfortable | F195 |
| Ask a specialist to look at the symbols. If nobody is found, the game already says so | F197 |
| Try all seven kitchen experiments and all seven crafts, following only the printed sheets. Remove any that fail. Each task needs six | #265, #273 |
| Play a family challenge | #269 |
| Ask a teacher about the lesson plans, and people from each culture about the sea legends. If nobody is found, the game already says so | F166, F187 |

### The 49 Creatures that wait for a person

They swim at their Dive Sites now, but cannot be Scanned. Each one opens by itself when its Facts have been checked. Version 1.0 does not wait for them. [The first 50](../research/more-creatures.md) have a list with the swaps, and the ones to look at first. The chain catshark is the one of them that is done. Another 100 came from [the new models](../research/new-models.md) (#339). The owner approved their Facts on 1 January 2027, so they are open. The American crocodile has a page, but no model, because no source puts it at Bimini.

The owner agreed [how they are checked, and in which order](../research/more-creatures.md#the-plan-for-checking-them). The table there keeps count.

1. Check the first 24 Creatures, if no expert has agreed by 28 January 2027.
2. Check the other 49, one Dive Site at a time. The chain catshark is done.

`SHOW_UNCHECKED=1 pnpm dev` opens all of them, to try them.

## The account steps

**To let CI run (step 1)**

1. The history holds the owner's email address on every commit. The owner has accepted that it becomes public.
2. On GitHub: Settings, General, Danger Zone, Change visibility, Make public. A run of CI on main then starts by itself.
3. Settings, Rules: protect `main`, require the check "CI passed", and let GitHub Actions push, because it commits each release.

**To publish the site (step 9)**

1. Settings, Pages: set the source to GitHub Actions and the custom domain to `deepwonder.adrianeyre.co.uk`.
2. In Cloudflare, add a `CNAME` record: name `deepwonder`, target `adrianeyre.github.io`, proxy status **DNS only**, so that GitHub can make the certificate.
3. When the certificate is ready, turn on Enforce HTTPS in Settings, Pages.
4. Settings, Secrets and variables, Actions, Variables: add `DEPLOY_PAGES` with the value `true`. Then run CI on main again.

## The device tests

The owner has no tablet, and does not have the laptop yet, so nothing here has been measured on either. Every one of these has to be done before the preview ends, and no issue tracks them. If either device has not been borrowed by 28 February 2027, measure the nearest one that you can find, and say so plainly in [the benchmark](../research/quality-benchmark.md).

Close other apps first, and plug the laptop in.

| Where | What | Passes at |
|---|---|---|
| Laptop | `pnpm build:app`, then `pnpm perf --quality auto` | 60 fps at every Dive Site |
| Laptop | `pnpm perf --quality auto --season winter --sites sardinerun` | 60 fps |
| Laptop | `pnpm perf --quality auto --activities F73,F118,F159` | 60 fps |
| Laptop | `pnpm perf --quality auto --activities boat,locker,locker-sub`, for the Avatar and its editor (#286, #292) | 60 fps |
| Laptop | `pnpm perf --quality auto --minutes 30 --sites reef` | 60 fps throughout, with level memory |
| iPad | [Open the game over Wi-Fi](testing.md#on-an-ipad-or-a-phone) with `#perf` at the end of the address. Press **Run test route** and write the result in [the benchmark](../research/quality-benchmark.md). Then visit each Dive Site, the same three activities, whose scenes show the rate in their corner, and the Avatar editor, where the numbers stay above the page | 30 fps |
| iPad | Steer with the stick while another finger looks around, tap to swim, and press every button on a Dive | Nothing is missed or covered |

If a Dive Site misses its target at the quality that the game picks, reduce its detail first and its animals second.

## Later checks with people

Nothing waits for these. The owner has closed the issue that listed them (#312).

| What | Features |
|---|---|
| Ask a diving instructor to read the kit check, the safety stop and the notes on ice diving | F53, F55, F58 |
| Ask someone who fishes for a living whether Marine reserve and Sustainable fishing treat them fairly | F93, F94 |
| Look at the 12 X-ray scans with someone who knows animal anatomy. The bones and organs were placed by hand | F86 |
| Ask a Player who uses a switch to play the core loop | F192 |
| Try a real gamepad, and look at the names on its buttons beside the prompts | F193 |
| Listen to quiet mode and sea music on real speakers and headphones, with someone who finds sudden sounds hard if possible | F85, F198 |
| Ask a teacher to send a class link and watch what the class sees | F97 |
| Save a film as a file on an iPad, in Safari | F84 |
| Draw in the sketchbook with a real finger and stylus on an iPad | F46 |
| Print a certificate, colouring sheet, sketch, the museum, the beach checklist and eight pledge cards on A4 and US Letter. Take the checklist to a British beach | F46, F82, F95, F171, F181 |
| Watch children try pass-and-play, a treasure hunt, bedtime mode, swimming as an animal, the Dive School courses, the penguins, the octopus's jar, the microscope and steering a shoal | F19, F21, F22, F44, F53 to F58, F71, F72, F75, F96, F98, F159 |
| Look at the vents, the prehistoric animals, the Arctic ice, the Expedition's vessel, the baitball, coral spawning, penguin chicks, the sardine run, the jellyfish bloom, the shrimp goby and the Boat gull beside real footage | F11, F27, F65, F69, F71, F73, F74, F76, F101, F109, F118 |

## For the person who checks the Facts

Start with [the doubtful ones](../research/fact-check.md), where every Creature and Dive Site was compared with its sources. These are uncertain too.

- Many sources are Wikipedia. Replace them with a scientific body where one says the same thing.
- The conservation status of the emperor penguin, leopard shark and ringed seal comes from Wikipedia pages that cite 2026 assessments.
- The hadal sea cucumber is described only to its family, and its size is an estimate. The sizes of the cave shrimp and the young loggerhead are estimates too.
- The vent mussel in the game belongs to the Snake Pit vents. Some vents have names that we made up, and the game says so.
- The Late Cretaceous sea is set about 80 million years ago, when the fossils of all four animals overlap. The dates for the mosasaur and Archelon are close to that edge, so check them first.
- One source suggests that the huge clams on that seabed may already have been scarce in the middle of the sea by then.
- The seamount is based on the depths around Cocos Island.
- The clues that help a child to find a Creature, and the descriptions of how each one looks, have no source of their own.
- Growth rates in coral restoration, the years between visits to the whale fall and the numbers in the time-lapse are examples, not measurements.
- In the life cycle of the emperor penguin, the size of the chick in the huddle is an estimate, and the page says so.
- The notes on what each Creature does at night and in each season come mostly from Wikipedia.
- In Trace the litter, each step has a source, but the replies about where the journey could have been stopped do not. One says that beach counts helped to change the law on cotton buds.
- The mantis shrimp and pistol shrimp are shown larger than life.
- The arrow worm, copepod and krill counts in the plankton net are made up by the game, and the page says so.
- Where sources disagree, the game uses cautious words or one of the two: the size of the Mariana snailfish and the day octopus, how long Weddell seals dive, and the deepest hadal prawn.
- The dates for the mosasaur, 86 to 80 million years ago, follow one species. The page about it does not give them exactly.
- "Slower, quieter ships help", in the page about sound, has no source yet.
