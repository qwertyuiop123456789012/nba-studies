# Results: before the shot falls

Run on 2026-12-31 with the locked plan. Full numbers are in `numbers.json`. The paper is `paper.pdf`. Version 1.0 is frozen in `versions/`.

## In plain words
When one more teammate went to the glass on a jump shot, the team came out ahead: about 5.5 points per 100 jump shots, counting makes and misses, until the other team's next trip was over. That is 2015-16, half a season. After shots that went in, where going brings nothing, we saw no price on the next trip. A small price can't be ruled out. The first and the second player to go each came out ahead. For a third there is too little data to say.

## Main numbers
37,398 jump shots in 631 games (22,901 misses, 14,497 makes). For one more teammate who went, 95% intervals.

| | Estimate | Interval |
|---|---|---|
| **V, net points per jump shot** | **+0.055** | **0.029 to 0.081** |
| Opponents' next trip after makes | +0.008 | -0.023 to 0.042, includes zero |
| Offensive rebounds per 100 misses | +8.5 | 7.3 to 9.6 |
| Net points per miss | +0.094 | 0.057 to 0.131 |
| Opponents' next trip after misses | +0.014 | -0.015 to 0.044, includes zero |
| Balance: goers on makes minus misses | -0.002 | -0.015 to 0.011, passes |
| V judged 0.6 seconds after release | +0.040 | 0.017 to 0.062 |

**Every planned check.** For one more teammate who went, 95% intervals. One that crosses zero can't be told from zero.

| Check | V, per jump shot | Rebounds per 100 misses | Opponents' trip after makes |
|---|---|---|---|
| Main result | +0.055 (0.029 to 0.081) | +8.5 (7.3 to 9.6) | +0.008 (-0.023 to 0.042) |
| Judged 0.6 seconds after release | +0.040 (0.017 to 0.062) | +5.4 (4.2 to 6.3) | +0.006 (-0.027 to 0.041) |
| Each team in each game on its own | +0.054 (0.028 to 0.080) | not computed | +0.007 (-0.026 to 0.042) |
| Each player on the floor held fixed | +0.052 (0.026 to 0.077) | +8.4 (7.1 to 9.5) | +0.010 (-0.024 to 0.043) |
| Only players who ran in | +0.054 (0.027 to 0.080) | +7.9 (6.7 to 8.9) | +0.006 (-0.029 to 0.040) |
| Within 6 feet counts as going | +0.056 (0.029 to 0.080) | +8.3 (7.3 to 9.2) | +0.001 (-0.029 to 0.036) |
| Within 10 feet | +0.054 (0.031 to 0.078) | +8.3 (7.2 to 9.3) | +0.001 (-0.032 to 0.036) |
| Moved in 4 feet | +0.056 (0.030 to 0.081) | +8.1 (7.1 to 8.9) | +0.007 (-0.024 to 0.039) |
| Moved in 6 feet | +0.064 (0.039 to 0.088) | +8.6 (7.4 to 9.6) | -0.003 (-0.037 to 0.031) |
| Threes | +0.065 (0.031 to 0.097) | +7.8 (6.3 to 9.2) | -0.004 (-0.045 to 0.041) |
| Long twos | +0.039 (0.003 to 0.076) | +9.7 (8.2 to 11.2) | +0.028 (-0.021 to 0.078) |
| A center goes | +0.052 (0.016 to 0.088) | +9.0 (7.2 to 10.7) | +0.007 (-0.039 to 0.059) |
| Anyone else goes | +0.057 (0.028 to 0.086) | +8.2 (7.1 to 9.2) | +0.009 (-0.027 to 0.046) |
| Last 24 seconds put back | +0.060 (0.032 to 0.086) | +8.2 (7.1 to 9.3) | +0.003 (-0.028 to 0.035) |
| Garbage time put back | +0.058 (0.032 to 0.083) | +8.4 (7.2 to 9.5) | +0.005 (-0.026 to 0.036) |
| First goer | +0.067 (0.031 to 0.102) | +9.5 (8.2 to 10.8) | +0.024 (-0.029 to 0.077) |
| Second goer | +0.065 (0.026 to 0.102) | +8.1 (5.9 to 10.0) | +0.005 (-0.051 to 0.068) |
| Third or fourth goer | -0.026 (-0.113 to 0.054) | +6.8 (2.6 to 10.5) | -0.036 (-0.141 to 0.075) |
| Players who ran BACK | +0.005 (-0.033 to 0.042) | -1.0 (-2.5 to 0.4) | +0.017 (-0.040 to 0.071) |

Two more planned numbers: opponents' next trip after a defensive rebound +0.017 (-0.013 to 0.049), and that price after makes minus after defensive rebounds -0.008 (-0.052 to 0.034). Both include zero.

Tipping point: 4.0 of the 8.5 extra rebounds would have to be false to bring the low end of V to zero, and 7.7 to bring V itself there. The line for "fragile" was 2.

## Did each hypothesis hold?
- **CC1 (main), V above zero: holds.**
- **CC2, a cost after makes: no cost detected.** Up to about 0.04 points a trip is not ruled out.
- **CC3, more rebounds: holds.**

## The owner's reading
Pasted by the owner in chat on 2026-12-31, after reading the results:

> I find the direction of the result convincing, although I am less confident in the magnitude. The apparent benefit of sending a first or second crasher persists across numerous specifications, but players may recognize favorable rebounding opportunities that the model cannot fully observe. I would encourage selective, aggressive offensive rebounding while remaining skeptical that systematically instructing another player to crash would produce the estimated 5.5-point improvement, particularly in today's NBA.

Claude had decided to go on to a draft (Stop B) before this was written, while the owner was away. The owner approved that later the same day.

## Exploratory
Not planned. Seen after the main result.
- **Habit.** Using how often the four players go in *other* games: V +0.068 (-0.053 to 0.185, includes zero), rebounds +9.4 (4.4 to 14.3). **LATER GAMES ARE INCLUDED in those other games, so this only describes.**
- **Where the goer started:** under 8 feet +0.051 (-0.012 to 0.117), 8 to 20 feet +0.055 (0.020 to 0.090), corner +0.066 (0.009 to 0.119), farther up +0.043 (-0.005 to 0.092). The differences can't be told from zero.
- **Reward and price per jump shot:** 0.068 (0.055 to 0.080) and 0.012 (-0.010 to 0.036). In the first 7 seconds the price is 0.017 (0.008 to 0.025). After the first 7 seconds it is -0.004 (-0.025 to 0.018), so nothing is seen to be given back.

**Two ideas from the owner, tested after the main result** (`code/transition.py`, `code/legs.py`). Both were written down in the scripts before they were run. Points per jump shot for one more goer:

| Goers | V | Price, first 7 s | Price, whole trip |
|---|---|---|---|
| Against the slowest third in transition | +0.061 (0.028 to 0.093) | +0.015 (0.003 to 0.029) | +0.010 (-0.022 to 0.045) |
| Middle third | +0.053 (0.015 to 0.092) | +0.012 (-0.000 to 0.024) | +0.019 (-0.013 to 0.050) |
| Against the best third | +0.052 (0.014 to 0.089) | +0.022 (0.004 to 0.040) | +0.007 (-0.022 to 0.038) |
| Best minus slowest | -0.009 (-0.053 to 0.033) | +0.006 (-0.014 to 0.026) | -0.003 (-0.042 to 0.037) |
| Runs less than most | +0.064 (0.030 to 0.097) | +0.022 (0.012 to 0.033) | +0.011 (-0.016 to 0.039) |
| Runs more than most | +0.043 (0.008 to 0.076) | +0.009 (-0.002 to 0.021) | +0.017 (-0.012 to 0.048) |
| Less minus more | +0.020 (-0.013 to 0.056) | +0.013 (-0.003 to 0.028) | -0.006 (-0.035 to 0.021) |
| Fresh (last 3 minutes of play) | +0.046 (0.015 to 0.078) | +0.020 (0.010 to 0.031) | +0.020 (-0.007 to 0.046) |
| Worked hard just before | +0.035 (0.002 to 0.068) | +0.023 (0.011 to 0.037) | +0.027 (-0.001 to 0.058) |
| Fresh minus worked | +0.011 (-0.025 to 0.047) | -0.003 (-0.016 to 0.010) | -0.008 (-0.040 to 0.025) |
| Seldom goes | +0.055 (0.017 to 0.094) | +0.021 (0.005 to 0.038) | +0.016 (-0.021 to 0.051) |
| Often goes | +0.062 (0.029 to 0.095) | +0.018 (0.008 to 0.027) | +0.010 (-0.019 to 0.038) |
| Seldom minus often | -0.007 (-0.048 to 0.033) | +0.003 (-0.016 to 0.023) | +0.007 (-0.028 to 0.043) |

- **Costlier against good transition teams? Can't tell.** The early price leans that way, and every difference in price includes zero. Going still came out ahead against the best third. Per step of the rating: early price +0.002 (-0.008 to 0.014), V -0.010 (-0.028 to 0.009), second-chance points -0.008 (-0.016 to -0.001). That last one is the only one of these three clear of zero, out of many looked at. Teams also sent slightly more players against better transition teams: +0.019 per step (0.003 to 0.031). Four other ratings, the split into thirds and one extra control: every difference in price includes zero. One of those ratings (the whole of 2015-16) uses LATER GAMES and only describes. The rating comes from ESPN's play-by-play through study 04, whose 2015-16 files miss about 1.3 baskets a game for each team. 2014-15 alone gives nearly the same answer. With the opponent's other scoring held fixed, the second-chance number includes zero too.
- **Only for players who run a lot? Not shown.** No difference in V is clear of zero, and low runners lean the other way. They also won more rebounds: +2.8 (1.0 to 4.7) per 100 misses.
- **Extra running:** 9.3 feet in the 12 seconds after the release (9.0 to 9.7), and 16.4 (15.7 to 17.0) for those who started over 20 feet away.
- **Later:** each time the same four had gone in the last 3 minutes, +0.003 (-0.015 to 0.019) net points now, which includes zero.
- Goers without a rating: 6% for usual speed, 25% for recent running, 30% for how often they go. Each pair covers a different set of shots.
- The how-often rating first compared players with a league average that included later games. The skeptic found it. It now uses earlier days only, and no verdict changed.
- These players chose to go. Making a reluctant player go is a different thing and isn't tested.
- After the first run of `transition.py` its intervals were widened by also redrawing whole opponents.

## The owner's marks, 2026-12-31 (added after the results, exploratory)
The owner marked the same 100 drawings without seeing Claude's marks or the rule's answers. He had been told that Claude and the rule agree 95.5% of the time. Each percentage is over single teammates, and the intervals redraw whole shots. Script: `code/compare_marks.py`. Numbers: `marking/agreement.json`.

| Compared | The 50 shots not used to pick the rule | All 100 |
|---|---|---|
| Rule and owner | 92.0% (88.5 to 95.5) | 92.0% (89.5 to 94.5) |
| Claude and owner | 93.5% (90.5 to 96.5) | 92.0% (89.5 to 94.2) |
| Rule and Claude | 95.5% (92.5 to 98.0) | 96.5% (94.8 to 98.0) |
| Always answering "stayed", against the owner | 68.0% | 67.2% |

- **The differences lean one way.** Of 32, the owner counted 29 players the rule left out, and left out 3 it counted. He saw 1.31 go per shot, and the rule 1.05.
- **Who they were:** 13 of the 29 ended 8 to 10 feet from the basket, just outside the rule's 8. Another 11 ended farther out after coming at least 2 feet closer.
- **Shots where nobody went:** 24 of the 100 by the rule, 14 by the owner, a gap of 10 (4 to 17). Over the whole study it is 24% with the rule and 17% with a 10-foot zone. So some of the "nobody went" shots may only look that way.
- **The number who went, which the study uses, matches on 71 of 100 shots.**
- **A wider zone fits him better.** The planned side check with 10 feet agrees with him 95.0% of the time (93.0 to 97.0), a gain of 3.0 points (1.3 to 4.8). Its net value was already in the paper: 5.4 points per 100 jump shots (3.1 to 7.8), next to 5.5 (2.9 to 8.1) for the main rule. The main rule stays as locked.
- These are marks of the same camera data, not film, by one person.

## Without timeouts, 2026-12-31 (exploratory, its own locked plan)
Asked for and approved by the owner. Plan: `plan-timeouts.md`, locked before the run. Script: `code/timeouts_price.py`, run once. Points per 100 makes unless it says otherwise.

| | Estimate |
|---|---|
| Price of one more goer, all 14,497 makes | 0.8 (-2.3 to 4.2), includes zero |
| Without the 810 early timeouts | 0.0 (-3.4 to 3.6), includes zero |
| **The change** | **-0.8 (-1.6 to 0.04), includes zero** |

- **Verdict: can't tell.** The interval is not wholly inside -1 to +1. The price went down, not up, so nothing here suggests that timeouts were hiding a cost.
- **The first result stays the main one.** Timeouts are called after the shot, so what is left is not a fair sample.
- **Weighted for the mix of situations:** a change of -0.7 (-1.6 to 0.3). No verdict, and no evidence that selection is harmless.
- **V:** 5.8 per 100 jump shots (3.1 to 8.5), against 5.5 (2.9 to 8.1). Change +0.3 (-0.02 to 0.6).
- **First 7 seconds:** change -0.2 (-0.5 to 0.01).
- **If those shots had carried a price of 0, 10, 20 or 30 each**, the price over all makes would be 0.0 (-3.2 to 3.4), 0.6 (-2.6 to 3.9), 1.2 (-2.0 to 4.5), 1.7 (-1.5 to 5.0). Every interval includes zero.

| Other versions | Change |
|---|---|
| Cut at 4 seconds | -0.7 (-1.6 to 0.1) |
| No time off the clock | -0.4 (-1.1 to 0.4) |
| All timeouts, early and late (keeps quick scores, so it is skewed) | -1.4 (-2.4 to -0.3) |
| Searching past fouls, violations and replays | -0.8 (-1.5 to 0.1) |
| Without the last 3 minutes and overtime | -0.8 (-1.5 to -0.1) |
| V, leaving out such misses too | +0.5 (0.1 to 0.8) per 100 jump shots |

All nine side checks lean toward a lower price or a higher V, and three are clear of zero. They are side checks, they all lean the same way as the main one, and the same selection problem applies.

**When timeouts happen.** All 810 early ones were charged to the other team. Of the 425 late ones, 400 were charged to the other team, 8 to the shooting team and 17 to no team. A charge doesn't show who wanted it: television timeouts are charged to a team too.
- **Goers: no link detected.** With the controls, one more goer goes with -0.5 points of a percent for early timeouts (-1.2 to 0.3) and 0.0 for late ones (-0.5 to 0.5). Both include zero.
- **Score and period:** early timeouts are more common when the shooting team is ahead, and late in games.

| Made shots | Early timeout | Late timeout |
|---|---|---|
| All | 5.6% (5.2 to 6.0) | 2.9% (2.7 to 3.2) |
| 0 goers | 5.5% (4.8 to 6.3) | 2.8% (2.2 to 3.3) |
| 1 goers | 5.4% (4.8 to 6.1) | 3.1% (2.7 to 3.5) |
| 2 goers | 5.7% (5.0 to 6.5) | 2.8% (2.2 to 3.3) |
| 3 or 4 goers | 7.7% (5.4 to 10.2) | 3.5% (1.9 to 5.3) |
| Shooting team ahead by over 15 | 6.1% (4.3 to 8.4) | 2.7% (1.4 to 4.2) |
| Shooting team ahead by 11 to 15 | 7.9% (6.3 to 9.7) | 3.7% (2.6 to 4.8) |
| Shooting team ahead by 6 to 10 | 8.2% (7.1 to 9.5) | 3.4% (2.6 to 4.3) |
| Shooting team ahead by 0 to 5 | 7.3% (6.4 to 8.3) | 3.5% (2.9 to 4.1) |
| Shooting team tied | 2.6% (1.6 to 3.8) | 2.3% (1.3 to 3.5) |
| Shooting team behind by 0 to 5 | 3.9% (3.2 to 4.5) | 2.6% (2.1 to 3.2) |
| Shooting team behind by 6 to 10 | 4.5% (3.6 to 5.4) | 2.7% (2.0 to 3.4) |
| Shooting team behind by 11 to 15 | 4.4% (3.0 to 6.2) | 2.3% (1.5 to 3.3) |
| Shooting team behind by over 15 | 4.0% (2.6 to 5.6) | 2.2% (1.2 to 3.2) |
| Quarter 1 | 3.2% (2.6 to 3.7) | 3.3% (2.7 to 3.8) |
| Quarter 2 | 3.5% (2.9 to 4.1) | 4.1% (3.5 to 4.7) |
| Quarter 3 | 6.1% (5.3 to 6.9) | 1.7% (1.3 to 2.2) |
| Quarter 4 | 10.7% (9.6 to 11.7) | 2.6% (2.0 to 3.2) |
| Overtime | 17.4% (8.7 to 26.8) | 2.2% (0.0 to 5.7) |
| Over 6 minutes left in the period | 5.1% (4.5 to 5.6) | 2.9% (2.5 to 3.4) |
| 3 to 6 minutes left in the period | 6.4% (5.7 to 7.3) | 3.5% (2.9 to 4.1) |
| 1 to 3 minutes left in the period | 5.7% (4.7 to 6.8) | 2.4% (1.8 to 3.0) |
| Under 1 minute left in the period | 6.4% (4.5 to 8.3) | 2.0% (1.1 to 3.0) |

**Claude's prediction** was a change under half a point. The estimate was larger, 0.8. "Can't tell" and no clear link to goers were right.

## Departures from the plan
- **Players held fixed:** only players seen on at least 300 shots got an average of their own (about 90% of appearances). The plan said "each player".
- **Redraws:** the side checks were first run with 400 redraws and not the 2,000 in the plan. The skeptic noticed. They were run again with 2,000, and those are the numbers here. No verdict changed.
- **Noise:** the real interval was a little wider than the rehearsal's. A true V of 0.03 would have been found about 62% of the time, not 74%.

The slip described in the plan (the real balance check was printed by a trial run before the lock) happened before it was locked.

**Rounding, corrected on 2026-12-31.** The saved results were rounded, and the paper's tables rounded them again, so some last digits were one off. `studies/_template/journal/precise.py` ran the same scripts again with the same seeds and no rounding. Every number agrees with the one saved before. The paper, `numbers.json` and the background now round once. No verdict changed. The one in a planned hypothesis: the price after made shots is 0.8 points per 100 makes (-2.3 to 4.2), not 0.9.

## Limits
- Nobody was told at random to go. Players may go when the way in is open.
- Players may read the ball in the air. Who went is judged at the rim. The version judged 0.6 seconds after release is smaller.
- Half of one season, ten years ago. Jump shots of 15 to 30 feet that reach the rim.
- Who "went" follows a rule picked from Claude's marks. The owner's own marks agree with it 92% of the time, and he counts more players as going. Nobody has checked it against film.
- The plan passed the skeptic on its third round and was approved by Claude, not by the owner. The owner approved it later, after the results were known.
- Claude's own prediction (+6 rebounds, V about +0.02, most likely "can't tell") was wrong in size.

## What it means for the forecasting model
Nothing yet. The app has no data on who goes to the glass.
