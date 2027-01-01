# Trying the game with children

How to run the one play test for version 1.0, for tasks #36 and #64. It also covers the Avatar editor (#129), the family challenge (#269) and the review of every release's scope. **Nobody has held one yet, so this page has no results.**

## Before

- Ask at least three children aged 7 to 11, and one aged 5 to 6 with an adult. Get permission from a parent or carer for each one.
- Have at least one child use the reference laptop and one use the reference iPad. The live site is not needed: [testing.md](testing.md#on-an-ipad-or-a-phone) explains how to open the game from your computer over Wi-Fi.
- Make a new Player for each child, with a nickname that is not their name. Leave every setting as it is.
- Do not film, photograph or record anyone.
- Allow about an hour, with a break after part 1.
- Tell the child: "We are testing the game, not you. You can stop whenever you like." If a child feels sick, stop at once.

## Part 1: can they steer? About 15 minutes

1. Choose **Plan a Dive**, then the Tropical reef, Scuba and day. Hand over the device when the Dive starts.
2. Say only: "Can you find a turtle, and find out what it is?" Start a timer.
3. For three minutes, do not help or point. If the child asks, say "What would you try?" Write down where they got stuck.
4. After three minutes, help if they need it. Then let them play freely for up to ten minutes.
5. Ask: "What was fun? What was annoying? Did your tummy or head feel funny? Would you play it again?"

## Part 2: can they play alone? About 20 minutes

1. Say: "Choose a Mission, do it, and come back to the Boat." Do not help.
2. Let the child choose what comes next, until 20 minutes have passed. Write down whether they used Scuba, the Submarine or both.
3. Ask: "Tell me two true things about the sea that you did not know before." Check each one against the Logbook.

## Part 3: the rest. About 20 minutes

The Avatar editor and the family challenge are part of version 1.0.

1. Say: "Make a diver that you like." Write down anything in the Avatar editor that needed your help.
2. Let two to four people of mixed ages play one **Family challenge**. Time it. Ask whether each of them had something useful to do.
3. With the child aged 5 to 6, let the adult help as they would at home. Only write down what was hard.

## Notes

Copy this table once for each child into `docs/research/play-tests.md`. Call the children A, B, C and D. **Never write a name, a school, a date of birth or anything else that could identify a child.**

| | Child A |
|---|---|
| Age | |
| Device | |
| Steered with (keys, mouse, stick or tapping) | |
| Steered without help? | |
| Scanned the turtle within three minutes, without help? | |
| Time to the first Scan of any Creature | |
| Finished a Mission and came back without help? | |
| Used Scuba, the Submarine or both | |
| Two new true things | |
| Used the Avatar editor without help? | |
| Where they were confused | |
| Motion sickness: none, a little, or stopped | |
| Passed 30 m? Did the Gentle Return feel like losing? | |
| Enjoyed it? What they said | |

For the family challenge, write down the number of people, their ages, the time it took and whether everyone had something to do.

## What has to pass

The owner agreed this on 31 December 2026, before any child had played, so that a poor result cannot be explained away later. The game stops being a preview only if all of these are true:

- Every child aged 7 to 11 steers without help.
- At least two in three of them Scan the turtle within three minutes, without help.
- Every child aged 7 to 11 finishes a Mission and comes back without help.
- Nobody stops because they feel sick.
- Every child aged 7 to 11 explains two new true things after 20 minutes.

If any of these fails, fix the cause and test again with at least one child who has not played before.

## Decision

The owner writes one of these below the notes, with the reason. Make an issue for each problem that was found. Fix or remove any feature that children could not use.

- **Continue**: everything above passed.
- **Change**: name what has to change, and test again.
- **Stop**: the way of moving does not work for this age, and [ADR 0004](../architectural-decision-record/0004-first-person-with-a-level-horizon.md) has to be reconsidered.
