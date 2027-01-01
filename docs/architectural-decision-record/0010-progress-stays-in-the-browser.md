# Progress stays in the browser

Each Profile is saved only in the browser on the device being used, under a nickname. A device can hold several Profiles, and each can be exported to a file. This follows from having no backend, and means no information about a child leaves the device.

## Consequences

- Progress does not move between devices unless a Grown-up exports and imports it.
- Clearing browser data deletes progress, so the game reminds Grown-ups to export.
- Saves belong to one web address, so `deepwonder.adrianeyre.co.uk` must not change after launch.
- Saves carry a version number, and newer versions of the game must open older saves.
- Imported files are untrusted: they are checked against a schema and limited in size.
