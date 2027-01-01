---
status: superseded by ADR 0019
---

# A second GitHub Pages site for the last Dive Sites

GitHub Pages limits each site to 1 GB. The planned 19 Dive Sites, at up to 60 MB each, could reach 1,140 MB. We propose that the first 12 stay on the main site, and that the seven in release 2.5 are served from a second Pages site, `deepwonder-assets.adrianeyre.co.uk`. The game loads them directly from there. Players only ever visit the main address.

This must be accepted or replaced before work on release 2.5 begins. Nothing earlier depends on it.

## Considered options

- **Stay on one site**: simplest, but the seven Dive Sites in release 2.5 would have to be dropped.
- **A file storage service, such as Cloudflare R2**: more room, but another service to manage, with possible costs.
- **Copy the files into the main site when it is built**, as DJ Experience does with its own assets site: rejected because the copies would count towards the main site's limit.

## Consequences

- The second repository, `deepwonder-assets`, is not created until it is needed.
- Published asset versions never change. The game names the exact version it needs and checks each file before using it.
- Both addresses belong to the project, so no request goes to a third party.
- Offline play has to store files from both addresses.
- If the second site is unavailable, its Dive Sites show as closed for now and the rest of the game still works.
- Narration in other languages and sign language videos could move there too if the main site runs short of space.
