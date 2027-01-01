# Narration is generated before release

All narration is made into audio files before release, using a voice model with an open licence and one British English voice for the Captain. Every child then hears the same clear voice, and it works offline.

## Considered options

- **The browser's built-in voices**: nothing to download, but they vary by device, can sound robotic and may send text to an outside service.
- **Recorded actors**: the best quality, but there is no budget, and every correction would need another recording.

## Consequences

- Audio counts towards the download limits and is loaded with its Dive Site.
- Changing a sentence means generating its audio again, so the build checks that text and audio match.
- Species names need pronunciation hints and must be listened to.
- The Buddy and crew use captions only, so that children follow a single voice.
