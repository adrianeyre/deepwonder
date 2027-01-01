# Finding people to review the game

Messages to copy, for #65 and features F166, F187, F191 and F197. Nothing has been sent. There is no budget, so each message says that the work is unpaid. Add your name, and a link once the site is live. Until then, offer to show the game on a call.

Only the person who checks the Facts can hold up the end of the preview, and only until 28 January 2027. After that, the owner checks the Facts, and the game goes on saying that no expert has reviewed them.

## Someone who knows marine biology (#65, #71)

**Ask:** a university's marine biology department, the education team of a public aquarium, or a marine conservation charity's education officer.

> Subject: Could you check the facts in a free ocean game for children?
>
> Hello,
>
> I have made deepwonder, a free game that teaches children aged 7 to 11 about the ocean. It has no adverts, accounts or tracking. Its first version has 117 sea creatures in 19 habitats, with 471 facts and 351 quiz questions, and each one has a source.
>
> Before I recommend it to families, I would like someone who knows marine biology to check that what it says is true. Every fact has been compared with its source by software, and the doubtful ones are listed first. You could do as much or as little as you have time for. One habitat has 4 to 9 animals, and I can send you a page with only those.
>
> There is no budget, so this would be unpaid. With your permission, I would record your name and the date beside what you checked. It can also be left out.
>
> Would you, a colleague or a postgraduate student be interested? If so, how long do you think it would take?

**Agree with them:** what they know about marine biology, how they send corrections, and how much time they have. Write that here, with their name only if they agree.

### How long it takes

`pnpm facts` prints the number of lines to check. A line is one Fact, size, food, range, status, Quiz question or note, at both reading levels.

| Part | Animals | Lines | At 2 minutes a line |
|---|---|---|---|
| Tropical reef | 9 | 113 | about 4 hours |
| Antarctic Peninsula | 8 | 101 | about 3½ hours |
| Deep ocean | 8 | 100 | about 3½ hours |
| Every other Dive Site | 4 to 6 | 45 to 78 | 1½ to 2½ hours |
| **Everything** | 117 | 1,424 | about 47 hours |

**Two minutes is a guess, because nobody has done it yet.** Ask the reviewer to time their first animal, and write the real figure here.

The 101 new pages in `content/drafts` are not in this table. `pnpm facts --drafts` makes their sheet and prints how many lines it has. See [the new Creatures](../research/new-creatures.md).

### How the review and sign-off work

1. Run `pnpm facts --sites reef`, with the Dive Sites that they chose. Send them `.cache/facts-to-check.html`, and [the doubtful Facts](../research/fact-check.md) for the same places.
2. For each line, they write **true**, **wrong**, or **true but misleading** for a child, and what would be better. A better source is welcome.
3. Correct what they found, run `pnpm narrate`, and send back only the lines that changed. Where they and a source disagree, use words that both accept, or leave the line out.
4. When they have no more corrections for an animal, they say so in writing. An email is enough. That is the sign-off.
5. Record it in `content/reviews.json`, as [the content guide](adding-creature-content.md#checking-by-a-person) explains. Set `expert` to `true` only for somebody who knows marine biology. The Logbook then stops saying that no expert has reviewed that animal.
6. If anything about the animal changes later, its sign-off stops counting, and `pnpm check:release` asks for it again.

If nobody has agreed by 28 January 2027, the owner follows the same steps for the first 24 Creatures, without `expert`. The newest Creatures do not wait for that date: [their plan](../research/more-creatures.md#the-plan-for-checking-them) says who checks them, and in which order.

## A teacher (F187)

**Ask:** a primary school teacher you know, or a local school's science lead.

> Subject: Would you look at six ocean lesson plans?
>
> Hello,
>
> deepwonder is a free ocean game for children aged 7 to 11. It comes with six lesson plans to print, each linked to the curriculum. No teacher has reviewed them yet.
>
> Could you read one or more, and tell me what would not work in your classroom? It is unpaid, and an honest "I would not use this, because…" is just as useful.

## Someone with experience of symbol support (F197)

**Ask:** a speech and language therapist, or a special school's communication lead.

> Subject: Are these symbols clear for children who do not read yet?
>
> Hello,
>
> deepwonder is a free ocean game for children. It can show a small picture beside key words, for those who do not read yet. The pictures are ordinary emoji images, not a set made for communication, because of licensing.
>
> Could you look at about 40 pictures with their words, and tell me which ones would confuse a child? It is unpaid, and should take less than an hour.

The words and pictures are in [symbols.md](../research/symbols.md).

## A blind or partially sighted Player (F191)

**Ask:** a local sight loss charity, or an online community of audio game players that allows such requests.

> Subject: Would you try the audio description in a free ocean game?
>
> Hello,
>
> deepwonder is a free ocean game. It has audio description, and it should be possible to explore, scan an animal and return without seeing the screen. So far, that has been tested only by software.
>
> Would you try it for about 30 minutes, and tell me where you were lost? It is unpaid. Adults are welcome to test it.

## People from the cultures behind the sea legends (F166)

**Ask:** somebody for each culture. Nobody has been asked yet, and these are only places to start.

| Story | Who to ask |
|---|---|
| Māui | A Māori language or cultural organisation, or a Māori society in the UK |
| The Mother of the Sea | An Inuit heritage organisation in Nunavut |
| The seal folk | The Orkney Museum, whose storyteller Tom Muir tells the version that the game follows |
| Urashima Tarō | The Japan Society in London |
| The bells under the bay | Eryri National Park, whose page the game follows |
| Mazu | A Chinese community association, or a Mazu temple. **Some people worship Mazu today** |
| Yemoja | A Yoruba cultural association. **Some people worship Yemoja today** |

> Subject: Is this story from your culture told with respect?
>
> Hello,
>
> deepwonder is a free ocean game for children. One page retells short sea stories from different cultures, and names the culture and source of each. One of them comes from yours.
>
> Could you, or somebody you suggest, read it and tell me if it is wrong, or should not be there at all? It is about 150 words. If you would rather it was removed, I will remove it.

**Afterwards:** change or remove the story as they ask. Write who was asked, when, and what they said in a new issue, with a name only if they agree. When every story has been checked, or nobody can be found, change `respect` in `content/activities/F166.json` to say which stories were checked. Until then, it says that none have been.
