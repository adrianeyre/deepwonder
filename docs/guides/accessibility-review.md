# Accessibility review by hand

For tasks #51 and #72. Automated rules pass, but they miss many problems. This takes about an hour with VoiceOver, once on a Mac and once on the reference iPad. **Nobody has done it yet.**

It does not replace a blind or partially sighted Player trying the game (F191).

## Start VoiceOver

- **Mac, in Safari:** press Command and F5. Move with Control, Option and an arrow key. Press Control, Option and Space to choose.
- **iPad, in Safari:** Settings, Accessibility, VoiceOver. Swipe right for the next item, and double tap to choose.

Turn the screen's brightness right down, or look away, wherever a step says "without looking".

## Steps

| | Do this | It passes if |
|---|---|---|
| 1 | On the first screen, without looking, turn on audio description | You can find it, and you hear that it is on |
| 2 | Make a Player and go aboard | Every field and button says what it is |
| 3 | Plan a Dive to the reef in the Submarine, with the autopilot on | You always know which Dive Site is chosen |
| 4 | Without looking, Scan one Creature and return to the Boat | You hear the place, the depth, where the animal is, and when the Scan can start and ends. It never talks over the Captain |
| 5 | Open that Creature in the Logbook, and change the reading level | Headings, Facts, diet, range and conservation status are read in order, and the change is announced |
| 6 | Answer a Quiz question wrongly, then correctly | You hear the hint, and then that it is right |
| 7 | Open every setting. Remap one key. Turn on larger text and the readable font | Each switch says whether it is on. Nothing is cut off |
| 8 | Open Settings during a Dive, then close it | You are back where you were |
| 9 | Mac only, VoiceOver off: do steps 2 to 7 with only the keyboard | You can always see where you are, nothing traps you, and Escape closes each window |
| 10 | Turn on the device's reduced-motion setting, and start a Dive | Nothing sways or zooms by itself |
| 11 | Turn the sound off, and then turn on the greyscale filter | No message is lost in either case |

## Results

Write the date, device, system version and a pass or fail for each step in `docs/research/accessibility-review.md`. Make an issue for every fail.
