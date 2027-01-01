# Ceiling study: rules written before any result

Written 2026-12-26, before computing anything. The only results seen so far are the ones already in the project docs and the repo (model 0.583, Vegas 0.578, previous lineup 0.593 and so on). The test seasons 2023-24 to 2025-26 were looked at in earlier work, so they are not a fresh test.

**Question.** With box scores and play-by-play, how good can pre-game NBA forecasts get, and where is the room left?

## Hypotheses, exactly as in the brief
- C1: most of the average miss is game-to-game luck. Even team ratings that know the whole rest of the season cut it by less than 0.5 points.
- C2: Vegas knows something our model doesn't, and mixing in our model adds little to Vegas.
- C3: knowing who plays is worth more than every remaining box-score or play-by-play idea put together.

## Game set
The 3,660 regular-season games of 2023-24, 2024-25 and 2025-26 with a closing line recorded before tip-off (as in `pipeline/vegas.py`). Nothing after 2026-12-25 is used. Everything tuned is tuned on seasons before 2023-24.

## Main comparison (part 3)
Same games, one step at a time. For each test season: least squares on margin with seasons 2019-20 up to the season before, win chance from a normal curve with the training spread, clipped to 0.01-0.99. Score: log loss. Also winners, average miss.
1. home court: constant
2. Elo: constant, elo
3. ratings: constant, elo, plain rating gap, back-to-back, travel, altitude
4. luck-adjusted: as 3 with the cleaned rating gap (rx)
5. previous lineup: as 4 plus dn and tal computed as if each team's previous-game available players were available tonight
6. true lineup: as 4 plus dn and tal from who was really available (the live model). NOT a real forecast: it knows who was active.
7. Vegas closing line
Each step's change gets a paired bootstrap 95% interval (10,000 draws, games resampled). A second bootstrap resampling whole dates checks it.

## How each hypothesis is judged
**C1.** Hindsight ratings = ridge ratings fitted on the same season's other games, the game's fold (of 10) held out. Penalty chosen on seasons before 2023-24. Compare average miss with step 4, same schedule inputs, no lineup information in either.
- Held: luck is more than half of the average miss AND the cut's whole 95% interval is below 0.5.
- Leaning yes: the cut is below 0.5 but the interval reaches 0.5. Failed: the cut is 0.5 or more, or luck is half or less.
- Second version, also reported: hindsight ratings that may drift through the season (two-sided time weights). If the two disagree, say so.

**C2.** Weights learned on earlier seasons with lines only.
- First half held: Vegas + model beats model alone in log loss, interval excludes zero.
- Second half held: Vegas + model improves on Vegas alone by less than 0.001, and the interval's best case is under 0.002.

**C3.** Value of who plays = log loss of step 5 minus step 6. Compare with:
- (a) tested ideas: everything else in box scores and play-by-play that we can build from earlier games, all added to step 6 at once with a ridge penalty tuned before 2023-24;
- (b) upper limit: what hindsight team ratings add to step 6. This bounds any idea that works by measuring team strength better.
- Held: who plays beats both, each difference's interval excluding zero. Held only against tested ideas: beats (a) but not (b). Otherwise failed or unsettled.

## Part 1, luck floor
Two ways: (A) split margin variance using ratings; (B) simulate games possession by possession from shot types. Convert strength spread and luck spread to log loss and share of winners, checking the conversion on Vegas first. Report a range with assumptions, never one number.

## Part 4, planned splits (model minus Vegas log loss, inside against outside)
1. Early season: either team has played fewer than 15 games.
2. After trades: either team has an available player who changed teams this season, within his first 10 games for it, averaging 15+ minutes.
3. Star returns: an available player among his team's top two by minutes who missed at least the 5 previous team games.
4. Late, nothing at stake: either team is out of reach of 10th place in its conference with games still to play.
Four looks, so also judge at 98.75%.

## Part 5, learning curve
Train the step 6 weights on random subsets of earlier games (100 up to all), score on the 3,660. Repeat for the bigger model in C3(a).

## Checks
Reproduce known numbers first. Change one later result and confirm earlier inputs do not move. Recompute the main numbers a second way. Anything not listed here is labelled exploratory.
