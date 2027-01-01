# Plan: what a rebounding percentage tells you

Written on 2026-12-31. **This is not a clean test, and can't be made one.** Almost every number in this paper was already seen in study 04. The paper tells one part of that study clearly. Everything in it is exploratory. This plan fixes, before they are run, three pieces that were not worked out in this form: the climbers, the second pair of teams, and the worked game. **Seen before the plan was written:** all of study 04, and Houston's table and the gap between the slopes (`docs/rebounding-series-plan.md`).

**Stop 0 and Stop A were decided by Claude while the owner was away.** He had asked for that in chat on 2026-12-31: to use its own judgment at the checkpoints and keep going until the papers are done. He has not read this plan.

## Question
If a rebound is worth the same at both ends of the floor, why does only the defensive percentage go with winning?

## Why it matters
Teams, writers and awards read rebounding percentages as if they were the value of rebounds.

## What is a retelling, and what we already expect
**This is a retelling of study 04 in terms a reader can picture, not a test that could have surprised us.** Study 04 already has the season-to-season slopes behind it (its Table "The same franchise, a year later", 0.18 and 0.71, and its section on teams that climbed). From those slopes the skeptic worked out what to expect before any new number was run: the rest of the game at about -1.4 points for the OREB% climbers and about +0.8 for the DREB% climbers. 47 of the 48 OREB% climbers were also in study 04's yearly top fives. That is before the adjustment below, which takes about 0.45 off both, so about -1.9 and +0.4, and a gap of about 2.2 to 2.3. **Whatever comes out, the paper may not call this a passed test.**

## Hypotheses
- **RP1 (main):** the rest of the game improves more for teams whose DREB% jumps than for teams whose OREB% jumps.
- **RP2:** for the OREB% climbers alone, the rest of the game gets worse.
- **RP3:** for the DREB% climbers alone, the rest of the game gets better.

## The one main comparison
- **Changes:** all 480 from one season to the next, 2006-07 to 2022-23, each measured against the league that season. OREB% and DREB% are study 04's, on live misses without garbage time. Net rating and its parts count whole games, as in study 04, with its corrected first chance (it ends at the first offensive rebound of a live miss).
- **Climbers:** the 48 changes (one in ten) with the largest rise in OREB%, and the 48 with the largest rise in DREB%. 10 changes are in both groups.
- **The rest of the game:** the change in net rating, minus the change in second-chance points per 100 possessions at that end (the team's own for OREB%, the opponents' for DREB%). It holds first chances at both ends and second chances at the other end.
- **Bouncing back:** climbers were weak teams the year before (about 2 points below average), and weak teams improve anyway. So the rest is **adjusted**: from each climber's change we take off what the changes outside that group of 48 lead us to expect for a team whose **rest of the game, at that same end, was as good or bad the season before** (a straight line fitted to those 432, one for each end). Net rating itself would take off too much, because part of a climber's bad net rating was the bad rebounding.
- **The number:** the adjusted average for the DREB% climbers minus the adjusted average for the OREB% climbers.

## Decision rules
- **Interval:** 95%, percentiles of 2,000 redraws of the 30 franchises with all their changes, and separately of the 16 season pairs. Climbers and the line are worked out again in each redraw, and both groups come from the same redraw. The wider one decides.
- **RP1 holds** if the interval of the gap is wholly above 0, **fails** if wholly below 0, and is otherwise "can't tell". RP2 holds if its interval is wholly below 0 and fails if wholly above. RP3 the other way round. Otherwise "can't tell".
- **Mixed outcomes.** If RP2 holds and RP3 can't be told, or the reverse, the paper may say the two ends differ only if RP1 holds. If RP1 can't be told, the paper says so, whatever the other two do.
- **Smallest effect worth finding:** a gap of 1 point per 100 possessions, about 2.5 wins. On shuffled numbers each average has an interval of about 1.3 either way, and the gap one of about 1.7. A true gap of 2.5 would be found about 80% of the time, one of 2.2 about 70%, and one of 1 about 20%.

## The second pair and the worked game
Pictures to help the reader. They are not evidence.
- **Second pair:** the single largest rise in DREB% compared with the league, main seasons. Its net rating is shown in the same parts as Houston's. The two pairs are not alike: Houston's is two seasons apart, reaches into the later seasons, and was chosen after its numbers were seen. The paper says so beside the picture.
- **Worked game:** Houston's 2024-25 game with the most live misses won back. If two tie, the earlier one. What its second chances brought, what the opponents made of the misses Houston didn't get, and the final score.

## Data and exclusions
Study 04's tables and exclusions. 2015-16 and 2012-13 miss many games (42% and 11%), so all numbers are repeated without changes that touch them, with one in ten of what is left (36). If a verdict changes there, the abstract says so. The later seasons, 2023-24 to 2025-26 (90 changes with 2022-23 to 2023-24, top 9), are shown beside, and are not clean. 2026-27 is not used.

## Quotes and sources
From study 04's paper, which says how far each source was read.

## Known traps
- **A big jump is partly luck,** and a lucky team on the glass is not lucky elsewhere. That pulls the rest of the game towards 0 at both ends, and more on defense: about 77% of the variation in one-season OREB% changes is real, and about 48% for DREB% (the skeptic's figures). So the DREB% number is likely too small. As a check, climbers are also picked on one half of the games and the rest is measured on the other half.
- **OREB% and shooting are tied by hand:** a team that makes more has fewer misses to chase, but the percentage is per miss, so this is small. Study 04 checked the kind of miss.
- **A jump is not a decision.** Teams change players and coaches at the same time. This says what comes with better rebounding, not what it causes.
- **The two climbs are not the same size** (about 4.2 points of OREB% against 3.2 of DREB%), so the gap is not "per point of rebounding".
- **Numbers from the skeptic** (47 of 48, 10 in both groups, 77% and 48%) are printed again by `climbers.py`, and the paper uses its figures. The shuffled intervals (1.3 and 1.7) and the odds of finding a gap are the skeptic's own and have no script here.
- **Bouncing back** is taken off with a straight line, which is only as good as the line.

## Secondary checks
Without the adjustment. Adjusted for the net rating of the season before, and for net rating and that end's second chances together. The 24 and 96 largest rises. The largest falls, with the sign turned. Climbers picked on one half of the games and the rest measured on the other. The parts of the rest, which add up to it apart from a small leftover (points the play-by-play doesn't have): own first chances, opponents' first chances, and second chances at the other end.

## The owner's prediction
Not given. **Claude's:** RP1 and RP2 hold, and RP3 can't be told.

## Changes after the skeptic's first round, before the lock
The first draft failed. It called the comparison new when study 04 nearly answers it, had no control for weak teams bouncing back, and never tested the difference between the two ends. All three are fixed above. No new number had been run. The second round failed too: the first adjustment used last season's net rating, which took off too much. It now uses the rest of the game. The third round passed, with three small corrections made after it.
