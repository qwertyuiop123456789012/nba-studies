# Lead-collapse study: plan for H2, H3 and the random-walk test (2026-12-26)

Saved after the H1 results and before any team channel, over/under effect or random-walk comparison was computed. Only file coverage and the over/under's average and spread by season had been seen.

## Hypotheses (copied exactly from the project description)
- H2: Teams with worse opponent offensive rebounding and turnover differentials lose more of their leads, and this effect is larger than the effect of shooting alone.
- H3: The shrinkage is larger in high-total games.

## Shared set-up
Regular seasons 2012-13 to 2025-26, same exclusions as step 1, halftime checkpoint. Pre-game strength = betting spread. 2026-27 not used.

## Team channels
Team-game ridge regressions within season, one per channel: value = league mean + offense(team) + defense(opponent). Channels TS%, TOV%, OREB%, weighted by opportunities scaled to mean 1. Penalties (offense/defense) from `schedule-adjustment-method.md`: TS 10/20, TOV 20/10, OREB 10/20. Not retuned.
For each game, only games on earlier dates in the same season are used. Both teams need at least 10 earlier games.
Each channel is standardised over the whole sample.

## H2
Sample: a team leads by 10 or more at halftime. View: the leading team.
Shrinkage S = halftime lead - final margin, in points.
- Possession weakness P = z(z(opponents' OREB% allowed) + z(own TOV% - opponents' TOV%)). Higher = worse.
- Shooting weakness H = z(TS% allowed - own TS%). Higher = worse.
Model: S on lead, leader's expected margin, leader's P and H, trailing team's P and H, season effects.
P and H are each in standard deviations, so one coefficient is compared with one coefficient.
Intervals: 2,000 bootstrap draws, resampling the leading team's season as a block.
Decision rule, both needed:
- H2a: the leader's P coefficient is above 0 (95% interval above 0).
- H2b: P coefficient minus H coefficient is above 0 (95% interval above 0).
Also report the smallest effect the design could reliably detect (80% power).

Secondary: (1) six separate channels for the leader, controlling for the trailer's six, with Holm-adjusted p-values; (2) rebounding as a differential instead of rebounds allowed; (3) all games with P and H multiplied by the lead; (4) channels from the rest of the season with the game's own date left out. That uses the future, so it is an upper limit on measurement quality, not a usable forecast; (5) no spread control, to show the "good teams are efficient" trap; (6) mid-Q3 and end of Q3.

## H3
"High-total" = the pre-game over/under, not the final total. A comeback changes the final total, so using it would be circular. The owner agreed to this.
Over/unders exist from the 2020 bubble to 2025-26. T = over/under standardised within season, so it is not a stand-in for the era.
Model, all games, home side: final margin = season effect + b*lead + g*spread + t*T + h*(lead x T).
H3 holds if h is below 0 with its 95% interval below 0. Intervals: 2,000 resamples of games within season.
Secondary: (1) all 14 seasons with an expected total built from both teams' earlier games; (2) top third against bottom third; (3) actual final total, reported only to show the bias; (4) also letting g vary with T; (5) other checkpoints; (6) does P's effect change with T.

## Step 4: does pure luck explain it?
Random walk with drift: rest-of-game change ~ Normal(drift, variance), drift = pre-game expected margin x share of game left, variance free of the score. So b = 1 and g = 0.5 at halftime.
Rival: the same with b and g estimated (mean reversion).
Parameters learned on 2012-13 to 2022-23, tested on 2023-24 to 2025-26. Main comparison: log loss of the halftime win probability, paired bootstrap of games. Also compare the predicted and actual average final margin and share of lost leads for teams up 16 to 24.
Secondary: is the pull-back per minute constant across the three checkpoints?

## Multiple testing
H2 and H3 are the two confirmatory tests here. Everything called secondary is descriptive. Anything not listed is exploratory and labelled so.
