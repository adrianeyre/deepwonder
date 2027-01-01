# Where each feature is

All 200 features in section 9 of the [product document](../product-requirements-document/deepwonder-prd.md), with the main file for each. 198 are finished. Two are removed from the roadmap. F99 (British Sign Language) is not built, as [section 9.11](../product-requirements-document/deepwonder-prd.md#911-playing-together-and-access) explains. F194 (more languages) has only drafts, as [section 9.21](../product-requirements-document/deepwonder-prd.md#921-comfort-and-access) explains.

The last column shows what only a person can still do for that feature. Checks that apply to everything, such as reviewing Facts and play testing, are in [before-release.md](before-release.md). A unit test keeps this list complete.

| ID | Feature | Release | Main file | Still needs a person |
|---|---|---|---|---|
| F1 | Boat | 1.0 | [Boat.tsx](../../src/ui/Boat.tsx) |  |
| F2 | Scuba | 1.0 | [dive.ts](../../src/game/dive.ts) |  |
| F3 | Submarine | 1.0 | [DiveScene.tsx](../../src/world/DiveScene.tsx) |  |
| F4 | Depth gauge | 1.0 | [depth.ts](../../src/sim/depth.ts) |  |
| F5 | World map | 1.0 | [Boat.tsx](../../src/ui/Boat.tsx) |  |
| F6 | Sonar | 1.0 | [sonar.ts](../../src/sim/sonar.ts) |  |
| F7 | Underwater scooter | 1.0 | [dive.ts](../../src/game/dive.ts), [You.tsx](../../src/world/You.tsx) |  |
| F8 | Small robot | 1.0 | [dive.ts](../../src/game/dive.ts) |  |
| F9 | Shipwrecks | 1.0 | [F9.tsx](../../src/activities/F9.tsx) |  |
| F10 | Caves and kelp mazes | 1.0 | [kelp.json](../../content/sites/kelp.json) |  |
| F11 | Hydrothermal vents | 1.0 | [vents.json](../../content/sites/vents.json) |  |
| F12 | Day and night | 1.0 | [presence.ts](../../src/game/presence.ts) |  |
| F13 | Weather and seasons | 1.0 | [weather.ts](../../src/sim/weather.ts) |  |
| F14 | Rock pools | 1.0 | [rockpools.json](../../content/sites/rockpools.json) |  |
| F15 | Realistic behaviour | 1.0 | [creatures.ts](../../src/sim/creatures.ts) |  |
| F16 | Scan | 1.0 | [scan.ts](../../src/sim/scan.ts) |  |
| F17 | Air-breathers | 1.0 | [creatures.ts](../../src/sim/creatures.ts) |  |
| F18 | Size comparison | 1.0 | [Logbook.tsx](../../src/ui/Logbook.tsx) |  |
| F19 | Swim-alongs | 1.0 | [F19.tsx](../../src/activities/F19.tsx) |  |
| F20 | Shark senses | 1.0 | [F20.tsx](../../src/activities/F20.tsx) |  |
| F21 | Echolocation | 1.0 | [F21.tsx](../../src/activities/F21.tsx) |  |
| F22 | Play as an animal | 1.0 | [F22.tsx](../../src/activities/F22.tsx) |  |
| F23 | Bioluminescence | 1.0 | [F23.tsx](../../src/activities/F23.tsx) |  |
| F24 | Camouflage | 1.0 | [F24.tsx](../../src/activities/F24.tsx) |  |
| F25 | Life cycles | 1.0 | [F25.tsx](../../src/activities/F25.tsx) |  |
| F26 | Migration | 1.0 | [F26.tsx](../../src/activities/F26.tsx) |  |
| F27 | Prehistoric Dive | 1.0 | [cretaceous.json](../../content/sites/cretaceous.json) |  |
| F28 | Logbook | 1.0 | [Logbook.tsx](../../src/ui/Logbook.tsx) |  |
| F29 | Narration | 1.0 | [speech.ts](../../src/audio/speech.ts) | Listening to the narration |
| F30 | Quizzes | 1.0 | [quiz.ts](../../src/game/quiz.ts) |  |
| F31 | Reading levels | 1.0 | [index.ts](../../src/content/index.ts) |  |
| F32 | Food web puzzle | 1.0 | [F32.tsx](../../src/activities/F32.tsx) |  |
| F33 | Sorting game | 1.0 | [F33.tsx](../../src/activities/F33.tsx) |  |
| F34 | Lab experiments | 1.0 | [F34.tsx](../../src/activities/F34.tsx) |  |
| F35 | Sound matching | 1.0 | [F35.tsx](../../src/activities/F35.tsx) |  |
| F36 | Real explorers | 1.0 | [F36.tsx](../../src/activities/F36.tsx) |  |
| F37 | Word glossary | 1.0 | [F37.tsx](../../src/activities/F37.tsx) |  |
| F38 | Grown-up summary | 1.0 | [F38.tsx](../../src/activities/F38.tsx) |  |
| F39 | Missions | 1.0 | [progress.ts](../../src/game/progress.ts) |  |
| F40 | Camera | 1.0 | [photos.ts](../../src/game/photos.ts) |  |
| F41 | Badges and Ranks | 1.0 | [progress.ts](../../src/game/progress.ts), [Awards.tsx](../../src/ui/Awards.tsx) |  |
| F42 | Submarine Upgrades | 1.0 | [progress.ts](../../src/game/progress.ts), [Awards.tsx](../../src/ui/Awards.tsx) |  |
| F43 | Customisation | 1.0 | [Locker.tsx](../../src/ui/Locker.tsx) | Children trying the editor, and the owner approving the models |
| F44 | Treasure hunts | 1.0 | [F44.tsx](../../src/activities/F44.tsx) |  |
| F45 | Hologram aquarium | 1.0 | [F45.tsx](../../src/activities/F45.tsx) |  |
| F46 | Certificates and colouring | 1.0 | [F46.tsx](../../src/activities/F46.tsx) |  |
| F47 | Litter clean-ups | 1.0 | [dive.ts](../../src/game/dive.ts) |  |
| F48 | Coral restoration | 1.0 | [F48.tsx](../../src/activities/F48.tsx) |  |
| F49 | Rescue missions | 1.0 | [F49.tsx](../../src/activities/F49.tsx) |  |
| F50 | Human impact | 1.0 | [F50.tsx](../../src/activities/F50.tsx) |  |
| F51 | Hand signals | 1.0 | [Signal.tsx](../../src/ui/Signal.tsx) |  |
| F52 | Buddy | 1.0 | [dive.ts](../../src/game/dive.ts) |  |
| F53 | Kit check | 1.0 | [F53.tsx](../../src/activities/F53.tsx) |  |
| F54 | Buoyancy challenge | 1.0 | [F54.tsx](../../src/activities/F54.tsx) |  |
| F55 | Safety stop | 1.0 | [dive.ts](../../src/game/dive.ts) |  |
| F56 | Compass course | 1.0 | [F56.tsx](../../src/activities/F56.tsx) |  |
| F57 | Drift dive | 1.0 | [F57.tsx](../../src/activities/F57.tsx) |  |
| F58 | Ice dive | 1.0 | [F58.tsx](../../src/activities/F58.tsx) |  |
| F59 | Robotic arm | 1.0 | [F59.tsx](../../src/activities/F59.tsx) |  |
| F60 | Repair puzzles | 1.0 | [F60.tsx](../../src/activities/F60.tsx) |  |
| F61 | Ballast puzzle | 1.0 | [F61.tsx](../../src/activities/F61.tsx) |  |
| F62 | Seabed mapping | 1.0 | [F62.tsx](../../src/activities/F62.tsx) |  |
| F63 | Sailing | 1.0 | [F63.tsx](../../src/activities/F63.tsx) |  |
| F64 | Crew | 1.0 | [F64.tsx](../../src/activities/F64.tsx) |  |
| F65 | Boat gull | 1.0 | [F65.tsx](../../src/activities/F65.tsx) |  |
| F66 | Research station | 1.0 | [F66.tsx](../../src/activities/F66.tsx) |  |
| F67 | Cleaning stations | 1.0 | [F67.tsx](../../src/activities/F67.tsx) |  |
| F68 | Whale fall | 1.0 | [F68.tsx](../../src/activities/F68.tsx) |  |
| F69 | Symbiosis pairs | 1.0 | [F69.tsx](../../src/activities/F69.tsx) |  |
| F70 | Whale identification | 1.0 | [F70.tsx](../../src/activities/F70.tsx) |  |
| F71 | Penguin colony | 1.0 | [F71.tsx](../../src/activities/F71.tsx) |  |
| F72 | Octopus puzzle | 1.0 | [F72.tsx](../../src/activities/F72.tsx) |  |
| F73 | Baitball | 1.0 | [F73.tsx](../../src/activities/F73.tsx) |  |
| F74 | Coral spawning | 1.0 | [F74.tsx](../../src/activities/F74.tsx) |  |
| F75 | Plankton microscope | 1.0 | [F75.tsx](../../src/activities/F75.tsx) |  |
| F76 | Sardine run | 1.0 | [sardinerun.json](../../content/sites/sardinerun.json) |  |
| F77 | Creature athletics | 1.0 | [F77.tsx](../../src/activities/F77.tsx) |  |
| F78 | Tag tracking | 1.0 | [F78.tsx](../../src/activities/F78.tsx) |  |
| F79 | Creature nursery | 1.0 | [mangrove.json](../../content/sites/mangrove.json) |  |
| F80 | Ask the Captain | 1.0 | [F80.tsx](../../src/activities/F80.tsx) |  |
| F81 | Design a creature | 1.0 | [F81.tsx](../../src/activities/F81.tsx) |  |
| F82 | Field sketchbook | 1.0 | [F82.tsx](../../src/activities/F82.tsx) |  |
| F83 | Guess who? | 1.0 | [F83.tsx](../../src/activities/F83.tsx) |  |
| F84 | Nature documentary | 1.0 | [F84.tsx](../../src/activities/F84.tsx) |  |
| F85 | Sea music | 1.0 | [F85.tsx](../../src/activities/F85.tsx) | Listening to it on real speakers |
| F86 | X-ray view | 1.0 | [F86.tsx](../../src/activities/F86.tsx) | A look at each scan by someone who knows animal anatomy |
| F87 | Myth or fact | 1.0 | [F87.tsx](../../src/activities/F87.tsx) |  |
| F88 | Ocean careers | 1.0 | [F88.tsx](../../src/activities/F88.tsx) |  |
| F89 | Maths missions | 1.0 | [F89.tsx](../../src/activities/F89.tsx) |  |
| F90 | Ocean scale model | 1.0 | [F90.tsx](../../src/activities/F90.tsx) |  |
| F91 | Reef survey | 1.0 | [F91.tsx](../../src/activities/F91.tsx) |  |
| F92 | Trace the litter | 1.0 | [F92.tsx](../../src/activities/F92.tsx) |  |
| F93 | Marine reserve | 1.0 | [F93.tsx](../../src/activities/F93.tsx) |  |
| F94 | Sustainable fishing | 1.0 | [F94.tsx](../../src/activities/F94.tsx) |  |
| F95 | Pledge cards | 1.0 | [F95.tsx](../../src/activities/F95.tsx) | Printing on real A4 and US Letter paper |
| F96 | Pass-and-play | 1.0 | [F96.tsx](../../src/activities/F96.tsx) |  |
| F97 | Classroom mode | 1.0 | [F97.tsx](../../src/activities/F97.tsx) | Trying a link with a teacher and a class |
| F98 | Bedtime mode | 1.0 | [F98.tsx](../../src/activities/F98.tsx) | Watching it on a real tablet at bedtime |
| F99 | British Sign Language | Removed | Not built | **Not built.** It needs fluent signers and their permission |
| F100 | Seasonal events | 1.0 | [F100.tsx](../../src/activities/F100.tsx) |  |
| F101 | Arctic sea ice | 1.0 | [arctic.json](../../content/sites/arctic.json) | Comparing the ice with real footage |
| F102 | Galápagos | 1.0 | [galapagos.json](../../content/sites/galapagos.json) |  |
| F103 | Flooded Amazon forest | 1.0 | [amazon.json](../../content/sites/amazon.json) |  |
| F104 | Lake Baikal | 1.0 | [baikal.json](../../content/sites/baikal.json) |  |
| F105 | Scottish coast | 1.0 | [scotland.json](../../content/sites/scotland.json) |  |
| F106 | Open blue water | 1.0 | [bluewater.json](../../content/sites/bluewater.json) |  |
| F107 | Sargasso Sea | 1.0 | [sargasso.json](../../content/sites/sargasso.json) |  |
| F108 | Seamount | 1.0 | [seamount.json](../../content/sites/seamount.json) |  |
| F109 | Mariana Trench | 1.0 | [mariana.json](../../content/sites/mariana.json) | Comparing the vessel with photographs of *Trieste* |
| F110 | Mexican cenote | 1.0 | [cenote.json](../../content/sites/cenote.json) |  |
| F111 | Pufferfish artist | 1.0 | [F111.tsx](../../src/activities/F111.tsx) |  |
| F112 | Pistol shrimp | 1.0 | [F112.tsx](../../src/activities/F112.tsx) |  |
| F113 | Hermit crab house swap | 1.0 | [F113.tsx](../../src/activities/F113.tsx) |  |
| F114 | Archerfish | 1.0 | [F114.tsx](../../src/activities/F114.tsx) |  |
| F115 | Cuttlefish light show | 1.0 | [F115.tsx](../../src/activities/F115.tsx) |  |
| F116 | Mantis shrimp | 1.0 | [F116.tsx](../../src/activities/F116.tsx) |  |
| F117 | Garden eels | 1.0 | [F117.tsx](../../src/activities/F117.tsx) |  |
| F118 | Jellyfish bloom | 1.0 | [F118.tsx](../../src/activities/F118.tsx) |  |
| F119 | Flying fish | 1.0 | [F119.tsx](../../src/activities/F119.tsx) |  |
| F120 | Remora hitchhiker | 1.0 | [F120.tsx](../../src/activities/F120.tsx) |  |
| F121 | Blubber test | 1.0 | [F121.tsx](../../src/activities/F121.tsx) |  |
| F122 | Gills and lungs | 1.0 | [F122.tsx](../../src/activities/F122.tsx) |  |
| F123 | Swim bladder | 1.0 | [F123.tsx](../../src/activities/F123.tsx) |  |
| F124 | Shark skin | 1.0 | [F124.tsx](../../src/activities/F124.tsx) |  |
| F125 | Countershading | 1.0 | [F125.tsx](../../src/activities/F125.tsx) |  |
| F126 | Whale heartbeat | 1.0 | [F126.tsx](../../src/activities/F126.tsx) | Listening to it on real speakers |
| F127 | Teeth and beaks | 1.0 | [F127.tsx](../../src/activities/F127.tsx) |  |
| F128 | Filter feeding | 1.0 | [F128.tsx](../../src/activities/F128.tsx) |  |
| F129 | Fish ear bones | 1.0 | [F129.tsx](../../src/activities/F129.tsx) |  |
| F130 | Eyes of the deep | 1.0 | [F130.tsx](../../src/activities/F130.tsx) |  |
| F131 | Wave tank | 1.0 | [F131.tsx](../../src/activities/F131.tsx) |  |
| F132 | Tides and the Moon | 1.0 | [F132.tsx](../../src/activities/F132.tsx) |  |
| F133 | Message in a bottle | 1.0 | [F133.tsx](../../src/activities/F133.tsx) |  |
| F134 | Salt and floating | 1.0 | [F134.tsx](../../src/activities/F134.tsx) |  |
| F135 | Moving plates | 1.0 | [F135.tsx](../../src/activities/F135.tsx) |  |
| F136 | Build an island | 1.0 | [F136.tsx](../../src/activities/F136.tsx) |  |
| F137 | Marine snow | 1.0 | [F137.tsx](../../src/activities/F137.tsx) |  |
| F138 | Acid test | 1.0 | [F138.tsx](../../src/activities/F138.tsx) |  |
| F139 | Water cycle | 1.0 | [F139.tsx](../../src/activities/F139.tsx) |  |
| F140 | Sound underwater | 1.0 | [F140.tsx](../../src/activities/F140.tsx) |  |
| F141 | Drone survey | 1.0 | [F141.tsx](../../src/activities/F141.tsx) |  |
| F142 | Hydrophone post | 1.0 | [F142.tsx](../../src/activities/F142.tsx) |  |
| F143 | Time-lapse camera | 1.0 | [F143.tsx](../../src/activities/F143.tsx) |  |
| F144 | Baited camera | 1.0 | [F144.tsx](../../src/activities/F144.tsx) |  |
| F145 | Plankton net | 1.0 | [F145.tsx](../../src/activities/F145.tsx) |  |
| F146 | Dive planner | 1.0 | [F146.tsx](../../src/activities/F146.tsx) |  |
| F147 | Map pins | 1.0 | [F147.tsx](../../src/activities/F147.tsx) |  |
| F148 | Dive replay | 1.0 | [F148.tsx](../../src/activities/F148.tsx) |  |
| F149 | Periscope | 1.0 | [F149.tsx](../../src/activities/F149.tsx) |  |
| F150 | Signal flags and Morse | 1.0 | [F150.tsx](../../src/activities/F150.tsx) |  |
| F151 | Animal tracks | 1.0 | [F151.tsx](../../src/activities/F151.tsx) |  |
| F152 | Whose egg? | 1.0 | [F152.tsx](../../src/activities/F152.tsx) |  |
| F153 | Shadow match | 1.0 | [F153.tsx](../../src/activities/F153.tsx) |  |
| F154 | Zoomed in | 1.0 | [F154.tsx](../../src/activities/F154.tsx) |  |
| F155 | Odd one out | 1.0 | [F155.tsx](../../src/activities/F155.tsx) |  |
| F156 | Photo jigsaws | 1.0 | [F156.tsx](../../src/activities/F156.tsx) | Trying a real photo |
| F157 | Word puzzles | 1.0 | [F157.tsx](../../src/activities/F157.tsx) |  |
| F158 | Code the robot | 1.0 | [F158.tsx](../../src/activities/F158.tsx) |  |
| F159 | Shoal steering | 1.0 | [F159.tsx](../../src/activities/F159.tsx) | Steering it with children |
| F160 | Call memory | 1.0 | [F160.tsx](../../src/activities/F160.tsx) |  |
| F161 | Ocean detective | 1.0 | [F161.tsx](../../src/activities/F161.tsx) |  |
| F162 | Lost diary | 1.0 | [F162.tsx](../../src/activities/F162.tsx) |  |
| F163 | Unknown species | 1.0 | [F163.tsx](../../src/activities/F163.tsx) |  |
| F164 | Lighthouse keeper | 1.0 | [F164.tsx](../../src/activities/F164.tsx) |  |
| F165 | Research voyage | 1.0 | [F165.tsx](../../src/activities/F165.tsx) |  |
| F166 | Sea legends | 1.0 | [F166.tsx](../../src/activities/F166.tsx) | Consultation with the cultures the stories come from |
| F167 | A day in the life | 1.0 | [F167.tsx](../../src/activities/F167.tsx) |  |
| F168 | History of diving | 1.0 | [F168.tsx](../../src/activities/F168.tsx) |  |
| F169 | Sunken harbour | 1.0 | [F169.tsx](../../src/activities/F169.tsx) |  |
| F170 | Choose-your-path stories | 1.0 | [F170.tsx](../../src/activities/F170.tsx) |  |
| F171 | Museum curator | 1.0 | [F171.tsx](../../src/activities/F171.tsx) | Printing on real A4 and US Letter paper |
| F172 | Submarine designer | 1.0 | [F172.tsx](../../src/activities/F172.tsx) |  |
| F173 | Postcards | 1.0 | [F173.tsx](../../src/activities/F173.tsx) |  |
| F174 | Photo editor | 1.0 | [F174.tsx](../../src/activities/F174.tsx) |  |
| F175 | Comic maker | 1.0 | [F175.tsx](../../src/activities/F175.tsx) |  |
| F176 | Paper models | 1.0 | [F176.tsx](../../src/activities/F176.tsx) |  |
| F177 | Reef builder | 1.0 | [F177.tsx](../../src/activities/F177.tsx) |  |
| F178 | Station designer | 1.0 | [F178.tsx](../../src/activities/F178.tsx) |  |
| F179 | Sing with whales | 1.0 | [F179.tsx](../../src/activities/F179.tsx) | Trying a real voice |
| F180 | Quiz maker | 1.0 | [F180.tsx](../../src/activities/F180.tsx) |  |
| F181 | Beach checklist | 1.0 | [F181.tsx](../../src/activities/F181.tsx) | Printing on real paper, and trying it on a British beach |
| F182 | Kitchen science | 1.0 | [F182.tsx](../../src/activities/F182.tsx) | Trying each experiment at home |
| F183 | Aquarium trip sheets | 1.0 | [F183.tsx](../../src/activities/F183.tsx) |  |
| F184 | Ocean-friendly shopping | 1.0 | [F184.tsx](../../src/activities/F184.tsx) |  |
| F185 | Water safety | 1.0 | [F185.tsx](../../src/activities/F185.tsx) | A check of the safety advice before each release |
| F186 | Family challenge | 1.0 | [F186.tsx](../../src/activities/F186.tsx) | Timing it with a family |
| F187 | Lesson plans | 1.0 | [F187.tsx](../../src/activities/F187.tsx) | Review by a teacher |
| F188 | Bedtime stories | 1.0 | [F188.tsx](../../src/activities/F188.tsx) |  |
| F189 | Ocean calendar | 1.0 | [F189.tsx](../../src/activities/F189.tsx) |  |
| F190 | Craft guides | 1.0 | [F190.tsx](../../src/activities/F190.tsx) | Trying each craft |
| F191 | Audio description | 1.0 | [speech.ts](../../src/audio/speech.ts) | A blind or partially sighted tester |
| F192 | Single-switch controls | 1.0 | [Assist.tsx](../../src/ui/Assist.tsx) | A Player who uses a switch |
| F193 | Gamepad | 1.0 | [Assist.tsx](../../src/ui/Assist.tsx) | Trying a real gamepad |
| F194 | More languages | Removed | [cy.json](../../tools/languages/cy.json) | **Not finished.** It needs fluent speakers. The drafts are hidden until then, the Facts are not translated, and there is no recorded narration in these languages yet |
| F195 | VR viewing | 1.0 | [F195.tsx](../../src/activities/F195.tsx) | A trial on a real headset. It has run only in an emulator |
| F196 | Guided autopilot | 1.0 | [dive.ts](../../src/game/dive.ts) |  |
| F197 | Symbol support | 1.0 | [icons.tsx](../../src/ui/icons.tsx) | Review by a specialist in communication symbols |
| F198 | Quiet mode | 1.0 | [sound.ts](../../src/audio/sound.ts) |  |
| F199 | Phone version | 1.0 | [phone.ts](../../src/ui/phone.ts) | Trying real phones |
| F200 | Practice pool | 1.0 | [session.ts](../../src/game/session.ts) |  |
