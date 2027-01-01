# Plan: does leaving out timeouts change the price of crashing?

Written on 2026-12-31, asked for and approved by the owner that day, and locked before anything was run. An exploratory addition to study 06. The first plan (`plan.md`), its main result and its verdicts stay as they are, whatever comes out here. **Nothing here goes in the abstract.**

**What had already been looked at:** the whole of study 06. Also counts (`code/timeouts.py`): a timeout came before the next play after 8.5% of the 14,497 made shots (1,235), by goers 8.3% (none), 8.5% (one), 8.5% (two) and 11.2% (three or four), and after 22.8% of the 566 makes in the last 3 minutes of the fourth quarter. And how long after the basket it came: up to 2 seconds for 810, 2 to 4 for 55, and over 4 for 370. No points have been worked out with these shots left out.

## Question
What is the price of one more goer after a made jump shot, when the other team had to play on? And when do timeouts happen?

## Why it matters
A timeout right after the basket lets the defense walk back and set. A player who crashed then can't be caught out, so these shots may hide part of the price.

## Words
- **Next play:** the next event in the play-by-play that isn't a timeout or a substitution. Fouls, violations and replays count as events and end the search.
- **Early timeout:** a timeout, by either team or an official one, before the next play and **at most 2 seconds of game clock after the basket**. 810 makes, 5.6%. The defense sets before the other team's trip starts.
- **Late timeout:** before the next play but more than 2 seconds after. 425 makes. **These stay in.** The trip had begun and the break had its chance. A trip that scores in 4 seconds can never have one, so leaving them out would throw away slow trips and keep quick scores.
- **Price after makes:** as in `plan.md`. The other team's points on its next trip for one more goer, with the same controls. Now 0.8 points per 100 makes (-2.3 to 4.2).

## The one main comparison
**TO1:** the price after makes without early timeouts, with its interval. Beside it, **the change:** that price minus the price after all makes, from the same redraws.

**The new price gets no verdict of its own.** If its interval is clear of zero, the first plan's verdict stays "no cost detected", and the paper says so beside it.

## Decision rules
- **Interval:** 95%, percentiles of 2,000 redraws of whole games and, separately, of the 30 shooting teams. The wider one decides.
- **The smallest change that matters is 1 point per 100 makes.** The change's interval decides:

| Interval of the change | Verdict |
|---|---|
| Wholly between -1 and +1 | No change that matters |
| Wholly above +1, or wholly below -1 | A change that matters |
| Anything else | Can't tell |

- **What a change would mean:** only that the shots left behind differ. It would not show that timeouts were hiding a price. Selection or chance would be likelier, for the reason below.

**What to expect, by hand.** If early-timeout shots have no price at all, leaving them out moves 0.8 to about 0.85, and the top of the interval from 4.2 to about 4.4. The noise in the change should be about 0.4, so its interval would reach about 0.8 either way. **The likely effect is far smaller than the noise. This can rule out a large change, and nothing finer.** "Can't tell" is the likeliest verdict, at about 6 in 10, and "no change that matters" comes about 4 times in 10. A true change would have to be about 2 points to be found 80% of the time. So "can't tell" is no surprise, and no hint of anything.

## What timeouts could hide, for a few supposed prices
Rough arithmetic, needing no guess about why timeouts are called: suppose the early timeouts had not been called, and those shots had a price of 0, 10, 20 or 30 points per 100. What would the price over all makes be? That is 0.944 x the new price + 0.056 x the supposed one, shown as a small table, with the new price's interval carried through. These are examples and not a maximum, and a share of shots only roughly matches their weight in a regression. With a new price of 0.85 it gives about 0.8, 1.4, 1.9 and 2.5.

## When timeouts happen (the owner's question)
For makes, with 95% intervals, early and late timeouts apart:
1. The share with a timeout, by goers (none, one, two, three or four), by score margin **before the shot** (0 to 5, 6 to 10, 11 to 15, over 15, ahead and behind), by period, and by time left in the period (over 6 minutes, 3 to 6, 1 to 3, under 1).
2. **Do goers go with timeouts?** A regression of early timeout (0 or 100) on goers, with the same controls, plus the four time bands in each period. If the interval includes 0, no link is detected. That doesn't prove there is none.
3. Which team it was charged to. That may not be who wanted it, because television timeouts can be charged to a team, and only 13 of the 1,235 are marked as official.

## The trap: nothing here removes selection
A timeout is called after the shot, so it may depend on what the crash did. A coach may call one because his team can't run. The makes without one are then not a fair sample, and no check below cures that. So the first result stays the main one.

**The mix of situations** can be put right, and only that. Each make without an early timeout is weighted by 1 / (1 - its chance of one). The chance comes from a logistic regression on the same controls and the time bands, without goers, with a light penalty (ridge, C = 1 on standardized columns) and weights cut at 5. It is fitted again in every redraw. Reported: the weighted price minus the price after all makes, with its interval. It has no verdict. **If it agrees with the change in TO1, that isn't evidence that selection is harmless.**

The study's own controls hold score and clock only roughly fixed: time left is a straight line with an average for each period, and timeouts jump late in games.

## Secondary checks
Reported whatever they show.
1. V, the net value over makes and misses, with the new price after makes in place of the old one. Misses and q don't change.
2. The first 7 seconds of the other team's trip, without early timeouts.
3. Other definitions: a cut at 4 seconds. Only timeouts with no time off the clock (449), because scorekeepers log shots late and some "early" ones may have come after the trip began. And all 1,235 timeouts, early and late, which has the fault described under "Late timeout".
4. Searching past fouls, violations and replays to the next shot, free throw, rebound or turnover.
5. Without the last 3 minutes of the fourth quarter and overtime.
6. Misses too: leave out misses where the other team got the rebound and a timeout came within 2 seconds of it. Kept apart, because that can only happen when the rebound is lost.

## Data and exclusions
The same 37,398 shots, play-by-play and exclusions as `plan.md`. Nothing new is downloaded.

## Known traps
- **Same data, seen before.** This can't confirm the first result.
- **The 2-second cut** was chosen after seeing how many timeouts fall on each side, but not any points. Few fall between 2 and 4 seconds.
- **A season ten years ago,** under that season's timeout rules.
- **Many slices.** Only the change has a verdict. The rest describes.
- **Goers chose to go,** as before. Prediction is not cause.

## The owner's prediction
Not given. He was asked before the lock. **Claude's:** a change under half a point, "can't tell" a little likelier than "no change that matters", and timeouts tied to the score and the clock but not clearly to goers.

## What would change in the paper
One paragraph, one row in the appendix table, and the limitation on timeouts rewritten.

## Changes after the skeptic's first round
The first draft failed. It left out timeouts called after the other team's trip had begun, its verdict could have changed the abstract though the expected effect is far below the noise, and it offered the weighted check as a cure for selection, which it isn't. All are fixed above, and "next play" is defined. Nothing had been run. The second round passed, with five small points fixed after it: the odds of each verdict, no verdict for the new price itself, counts that the named script prints, the supposed prices called examples, and the weights fitted in every redraw.
