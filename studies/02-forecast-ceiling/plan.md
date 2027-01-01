# Ceiling study: brief written before the study (2026-12-26)

Copied from the project doc `two-sides-plan.md`. Each run also wrote a longer rules file (`PREREGISTRATION.md`), which is not in this repo yet.

**Question.** With box scores and play-by-play, how good can pre-game NBA forecasts get, and where is the room left?

**What we know.** On 3,660 games with a line: Vegas closing 0.578 log loss, our model 0.583 when told who played, 0.593 with only each team's previous lineup. Winners about 69%. Average miss 10.72 against 10.62.

**Hypotheses, fixed now.**
- C1: most of the average miss is game-to-game luck. Even team ratings that know the whole rest of the season cut it by less than 0.5 points.
- C2: Vegas knows something our model doesn't, and mixing in our model adds little to Vegas.
- C3: knowing who plays is worth more than every remaining box-score or play-by-play idea put together.

**Parts.**
1. *Luck floor.* Split the variance of the final margin into team strength, known factors and luck. Do it two ways: from ratings, and by simulating games from possessions and shot types. Turn it into the best possible log loss and share of winners.
2. *Hindsight limit.* Ratings fitted on the whole season with the game itself left out (or its fold held out). This is an upper limit on strength from scores, not a usable forecast.
3. *Information ladder.* Same games, one step at a time: home court, Elo, ratings, luck-adjusted ratings, previous lineup, true lineup, Vegas. Show what each step buys.
4. *What Vegas knows.* Fit result on both forecasts. Then ask when Vegas beats us: early season, after trades, when stars return, late-season games with nothing at stake.
5. *Learning curve.* Does more training data still help, or are we data-limited?
6. *Shortlist.* At most five ideas worth trying, each with a rough size and why.

**Main comparison.** Part 3 on one common set of games, with paired bootstrap intervals.

**Be careful.** A closing line is a strong benchmark, not a proven limit. A hindsight rating can still leak the game's own result if it isn't held out. Don't give one "theoretical best" number without its range and assumptions.
