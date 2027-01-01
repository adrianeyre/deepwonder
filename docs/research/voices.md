# Voices for the Captain

**The owner chose Kokoro `bm_fable`, a British male voice, on 31 December 2026.** Its licence is Apache 2.0, which allows the finished audio to be published with the game. This page is the comparison that task #54 asks for.

The owner asked for a British man, so the four male Kokoro voices below replaced an [earlier shortlist](#the-earlier-shortlist). "Voice models" in the task is read as "voices", because few open models have a British male voice that is clear and may be redistributed.

## Listen to them

| Voice | Sample | Grade from its author | Words that differed, out of 66 | Speech |
|---|---|---|---|---|
| **`bm_fable`, chosen** | [kokoro-bm-fable.mp3](voices/kokoro-bm-fable.mp3) | C | 4 | 28.8 s |
| `bm_george` | [kokoro-bm-george.mp3](voices/kokoro-bm-george.mp3) | C | 5 | 31.9 s |
| `bm_lewis` | [kokoro-bm-lewis.mp3](voices/kokoro-bm-lewis.mp3) | D+ | 4 | 32.1 s |
| `bm_daniel` | [kokoro-bm-daniel.mp3](voices/kokoro-bm-daniel.mp3) | D | 8 | 27.4 s |

All four belong to [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M), whose author says it was trained on permissively licensed and synthetic speech. The [grades](https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md) are the author's own.

`bm_fable` shares the best grade and the fewest differing words. A slower voice also makes larger files, and `bm_fable` adds little to [the size of the site](new-models.md#size).

## British male voices that were left out

| Voice | Why |
|---|---|
| Piper `en_GB-alan-medium` | Its recordings are "all rights reserved" |
| Piper `en_GB-northern_english_male-medium` | Its recordings are share-alike, which [ADR 0009](../architectural-decision-record/0009-open-code-and-redistributable-assets.md) does not accept |
| Piper `en_GB-vctk-medium`, speakers `p226` and `p258` | The licence, CC BY 4.0, is suitable, but 16 to 22 words of 66 differed. Piper speaks a little differently each time |

## The script

It has a greeting, a safety line, a large number and five difficult names: Grimpoteuthis, elasmosaurs, mosasaurs, remipede and nudibranch. No voice was given any help with pronunciation.

## How clarity was checked

A speech recogniser (Whisper base, English) wrote down what it heard. Fewer words that differ from the script suggests clearer speech, but the recogniser also spells some words its own way, such as "meters". It cannot judge warmth, character or whether a name is right. `node tools/narration/compare-voices.mjs` does the comparison again.

## The earlier shortlist

These were compared before the owner asked for a male voice. The game used `bf_emma` while it was being built.

| Voice | Sample | Licence | Words that differed, out of 66 | Speech |
|---|---|---|---|---|
| Kokoro `bf_emma` | [kokoro-bf-emma.mp3](voices/kokoro-bf-emma.mp3) | Apache 2.0 | 8 | 28 s |
| [Piper](https://huggingface.co/rhasspy/piper-voices) `en_GB-cori-high` | [piper-cori-high.mp3](voices/piper-cori-high.mp3) | MIT, from public domain recordings | 11 | 26 s |
| Piper `en_GB-alba-medium`, Scottish | [piper-alba-medium.mp3](voices/piper-alba-medium.mp3) | MIT, from CC BY 4.0 recordings, which need a credit | 13 | 25 s |

## To change the voice

Set `VOICE` to another Kokoro voice and run `pnpm narrate`. To use Piper instead, `tools/narration/compare-voices.mjs` shows how to run it, and `tools/narration/speak.mjs` is the only file to change. Every line has to be recorded again, which takes about an hour and a half on a fast laptop.

`content/pronunciation.json` holds the hints for difficult names, whichever voice is used. When a hint changes, `pnpm narrate` speaks every line that uses it again, and the build fails until that is done.

## How the names are said

The voice turns words into sounds before it speaks, and `pnpm --dir tools/narration say "Galápagos penguin"` prints those sounds, in the International Phonetic Alphabet. With no words, it prints the name of every Creature and Dive Site and every word in the glossary.

On 31 December 2026, the names of all 117 Creatures, the glossary and 468 other unusual words were read this way. Most of the wrong ones were found then, and places and people were read again afterwards. About 70 names and words now have a hint, new or corrected. For example, Galápagos was said "gala-pay-goze", Trieste "tryst" and cichlid "sitch-lid". This shows that the right sounds are asked for. It does not show that they sound natural, so somebody still has to listen to the names.

## Welsh, French and Spanish

These are for F194, which is [waiting for fluent speakers](../product-requirements-document/deepwonder-prd.md#921-comfort-and-access). Kokoro has French and Spanish voices but no Welsh one, so all three use Piper. Licences were read on 31 December 2026.

| Language | Voice | Sample | Licence of the recordings | Still to confirm |
|---|---|---|---|---|
| Welsh | `cy_GB-bu_tts-medium` | [draft-cy.mp3](voices/draft-cy.mp3) | CC BY on the voice's own page. The page of the recordings says CC0 | Which of the two is right |
| French | `fr_FR-siwis-medium` | [draft-fr.mp3](voices/draft-fr.mp3) | CC BY 4.0, which needs a credit | |
| Spanish | `es_ES-davefx-medium` | [draft-es.mp3](voices/draft-es.mp3) | CC0 | |

Two others were left out. French `upmc` is share-alike, which [ADR 0009](../architectural-decision-record/0009-open-code-and-redistributable-assets.md) does not accept. Welsh `gwryw_gogleddol` was made from another voice whose terms have not been checked.

The words in the samples are unchecked drafts. A speech recogniser understood the French and Spanish clearly and the Welsh only roughly, so the Welsh voice needs the closest listening. Only a fluent speaker can say whether any of them is good enough for children.

To record a language once its text is checked, install `espeak-ng` and run `pnpm narrate --language cy`, `fr` or `es`. The tool refuses a language that has not been checked, unless `--draft` is added.
