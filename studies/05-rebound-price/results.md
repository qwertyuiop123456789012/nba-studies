# Results: what a rebounding percentage tells you

Run on 2026-12-31 with the locked plan. **A retelling of study 04, not a clean test.** Full numbers: `numbers.json`. The paper is `paper.pdf`. Version 1.0 is frozen in `versions/`.

## In plain words
One rebound is worth the same to whoever gets it, 1.21 points. The percentages look so different because of the teams that have them. When a team's offensive rebounding jumped, the rest of its game got about 2 points worse per 100 possessions. When a team's defensive rebounding jumped, we can't tell whether the rest changed (-0.7 to +1.4). The difference between the two is clear in the planned comparison, but includes zero in four of the nine checks.

## Main numbers
480 changes from one season to the next, 2006-07 to 2022-23. The 48 biggest rises at each end. Points per 100 possessions, 95% intervals, bounce-back taken off.

| | Estimate | Interval |
|---|---|---|
| **Gap: DREB% climbers minus OREB% climbers** | **+2.4** | **0.8 to 4.0** |
| Rest of the game, OREB% climbers | -2.1 | -3.3 to -0.7 |
| Rest of the game, DREB% climbers | +0.3 | -0.7 to 1.4, includes zero |

Every check, for each end and for the gap:

| | OREB% climbers | DREB% climbers | Gap |
|---|---|---|---|
| Planned: 48 a side | -2.1 (-3.3 to -0.7) | +0.3 (-0.7 to 1.4) | +2.4 (0.8 to 4.0) |
| No bounce-back taken off | -1.6 (-3.2 to -0.2) | +0.8 (-0.4 to 1.9) | +2.4 (0.6 to 4.2) |
| Bounce-back by net rating | -2.5 (-3.8 to -1.1) | +0.0 (-1.1 to 1.1) | +2.5 (0.9 to 4.1) |
| By net rating and second chances | -2.1 (-3.4 to -0.8) | +0.7 (-0.4 to 1.8) | +2.8 (1.2 to 4.5) |
| 48 largest falls, sign turned | -1.5 (-2.5 to -0.2) | +1.14 (0.01 to 2.69) | +2.6 (0.8 to 4.2) |
| Without 2012-13 and 2015-16 | -1.7 (-3.2 to -0.5) | +0.0 (-1.2 to 1.4) | +1.7 (0.2 to 3.8) |
| Picked and measured on different games | -1.6 (-2.8 to -0.3) | +0.1 (-0.9 to 1.1) | +1.7 (-0.2 to 3.5) |
| 24 largest rises | -1.6 (-3.8 to -0.1) | -0.5 (-1.9 to 1.4) | +1.1 (-0.7 to 4.0) |
| 96 largest rises | -0.92 (-1.83 to 0.01) | -0.0 (-0.9 to 0.9) | +0.9 (-0.2 to 2.0) |
| Later seasons, 9 a side | -1.4 (-7.4 to 5.3) | +2.7 (-0.8 to 7.0) | +4.1 (-1.6 to 9.5) |

An interval that crosses zero can't be told from zero. So RP2 is not firm in the 96 largest rises or the later seasons, and among the largest *falls* on defense the rest moves the same way, just clear of zero.

From study 04, already known: price 1.21 (1.20 to 1.22), slopes +0.02 (-0.22 to 0.27) and +1.07 (0.76 to 1.36), a point of either percentage 0.57 (0.57 to 0.58) if it came alone.

## Did each hypothesis hold?
- **RP1 (main), the gap is above zero: holds.**
- **RP2, the rest gets worse for OREB% climbers: holds.**
- **RP3, the rest gets better for DREB% climbers: can't tell.** Study 04, comparing each franchise with itself over all its seasons, did find that better defensive rebounding comes with better first chances at both ends (per point: own +0.27, 0.08 to 0.46, and opponents' +0.33, 0.15 to 0.49; exploratory, from `v2_puzzle.py`, not in study 04's paper). From one season to the next those were +0.14 (-0.05 to 0.33) and +0.11 (-0.09 to 0.30), and both included zero.

Study 04's numbers pointed to all of this before the run (about -1.9, +0.4 and 2.2 to 2.3). It is not a passed test.

## The owner's reading
Pasted by the owner in chat on 2026-12-31, after reading the results:

> I would absolutely still want my team to pursue offensive rebounds. The value of offensive rebounding appears to be obscured by its association with weaker shooting, which makes me particularly interested in teams and players capable of generating additional possessions without sacrificing spacing or first-chance efficiency.

Claude had decided to go on to a draft (a checkpoint called Stop B) before this was written, while the owner was away. The owner approved that later the same day.

## Adams and Şengün on the floor together
**The owner's prediction, 2026-12-31, written here before the number was opened:** Houston got back **47.5%** of its own misses with both on the floor in 2025-26 (plausible range 42% to 53%, about 170 of 358). His reasons: more than the team's 37.6%, because the two fit together inside and occupy several defenders. Less than the 51.8% published for 2024-25, because of luck in a small sample, defenses adjusting and different lineups.

**How it will be counted, fixed before opening it:** Houston's own live misses in 2025-26, garbage time left out, all ten players known. The share won back with both on the floor, against all of Houston's other misses. What the pair adds to the team's percentage is its share of the misses times that difference, set against Houston's lead over the league average. 95% intervals redraw whole games. The same for 2024-25, beside it. Exploratory.

**What came out** (`code/houston_pair.py`, opened after the above was written):

| | 2024-25 | 2025-26 |
|---|---|---|
| Won back with both on | 49.7% (42.9 to 55.7), 85 of 171 | **44.5% (39.9 to 48.9), 146 of 328** |
| Won back otherwise | 34.5% (32.8 to 36.2) | 36.9% (35.0 to 38.9) |
| Share of the team's misses | 4.3% | 9.0% |
| Added to the team's percentage | 0.7 points (0.2 to 1.2) | 0.7 points (0.2 to 1.2) |
| Houston's lead over the league, these misses | 7.1 points | 8.6 points |
| Share of the lead | 9% (3 to 18) | 8% (2 to 15) |
| Adams on, Şengün off | 43.2% (39.1 to 47.3), 680 misses | 43.8% (38.3 to 49.7), 372 misses |

- **The owner's 47.5% was 3 points high,** and inside both his own range and the interval. He was right that it would be above the team's 37.6% and below the season before.
- **The pair explains under a tenth of Houston's lead.** It was good but not on the floor much.
- **It may be Adams more than the pair.** With him and without Şengün, Houston won back 43.2% in 2024-25 (against the pair's 49.7%) and 43.8% in 2025-26 (against 44.5%). Both differences include zero.
- **328 misses, not 358.** The older count (in an earlier working note, and the paper until now) took in misses where the play-by-play doesn't show exactly five players a side. This one leaves them out, as written above before opening.

## Exploratory
All of study 04's part of the paper. The two Houston seasons were picked after its numbers were seen. The Milwaukee pair and the Portland game were picked by a rule in the plan and are pictures, not evidence.

## Departures from the plan
**One, put right.** The plan said the worked game would show what the opponents made of the misses Houston didn't get back (42 points). The first draft of the paper left it out. The skeptic noticed, and it is in now. **A second one, a correction made on 2026-12-31.** The worked game said Houston's 29 recoveries led to 36 points. That counted a basket once for every rebound on the same trip. The 29 recoveries came on 19 possessions and led to 24 points. `climbers.py` now counts each possession once, and the saved value is corrected. Portland's 7 and 42 don't change, and no other number uses this one. A review agent found it. After the run one line of `climbers.py` was rewritten to avoid a warning. The numbers can't change from it.

**Rounding, corrected on 2026-12-31.** The saved results were rounded, and the paper's tables rounded them again, so some last digits were one off. `studies/_template/journal/precise.py` ran the same scripts again with the same seeds and no rounding. Every number agrees with the one saved before. The paper, `numbers.json` and the background now round once. No verdict changed. Two printed changes moved: Milwaukee's net rating rose 8.8, not 8.7, and Houston's second-chance defense fell 0.2, not 0.3.

## Limits
- Teams change players and coaches at the same time. This says what comes with better rebounding, not what it causes.
- The size depends on where the line for "biggest" is drawn.
- The second build got 1.87 and not 1.69 for the gap without 2012-13 and 2015-16. `review.md` says why.
- Season totals from study 04 were used by both builds, so an error there would be in both.

## What it means for the forecasting model
Nothing new. OREB% across teams should not be read as the value of a rebound.
