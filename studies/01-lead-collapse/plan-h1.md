# Lead-collapse study: plan written before any results (2026-12-26)

Only file structure, coverage and spread quality had been looked at when this was saved. No lead, slope or shrinkage had been computed.

## Claim being tested
Joe Mazzulla, October 2026: up 20 is "analytically" only a 15-point lead, "because of the variance of that game" (CelticsBlog).

## Hypotheses (copied exactly from the project description)
- H1: Leads shrink by a meaningful fraction over the second half; the survival slope is below 1.0.
- H2: Teams with worse opponent offensive rebounding and turnover differentials lose more of their leads, and this effect is larger than the effect of shooting alone.
- H3: The shrinkage is larger in high-total games.

This document covers step 1, which tests H1. H2 and H3 are not touched here; they get their own plan before they are run.

## The one main comparison
Halftime survival slope against 1.0, regular seasons 2012-13 to 2025-26.

Model, one row per game, always from the home team's side:
`final margin = season constant + b * lead at checkpoint + g * pre-game expected margin`

- `b` is the survival slope: how many points of final margin go with one more point of lead, between teams expected to be equally good.
- Pre-game expected margin = the betting spread (brief: "point spreads if obtainable, otherwise a self-computed Elo rating").
- Halftime is the main checkpoint because H1 says "over the second half".

## Decision rule (Claude's reading of H1; the hypothesis itself is unchanged)
- "Below 1.0" holds if the whole 95% interval for `b` is below 1.0.
- "Meaningful fraction" holds if the estimate is also 0.95 or lower. H1 gives no number, so 5% is a choice made here, before seeing results.

## Second question: is up 20 really up 15?
Games where a team leads by 16 to 24 at the checkpoint, from the leader's side. Regress final margin on (lead - 20), the leader's expected margin and centred season terms. The constant is the average final margin of a 20-point lead between evenly matched teams. Compare with 15 (Mazzulla) and 20 (no shrinkage). Also show the raw average with no strength control.

## Benchmark: what luck alone predicts
If scoring after the checkpoint is random and does not depend on the score, the future swing averages zero for equal teams. Then `b` = 1.0, and `g` = the share of the game left (0.50 at halftime, 0.375 at mid-Q3, 0.25 after Q3). So luck widens the range of outcomes but does not by itself shrink the average lead. A slope below 1.0 needs something else, such as teams playing differently when ahead or behind. The full random-walk comparison is step 4 of the brief.

## Checkpoints
Halftime; 6:00 left in Q3; end of Q3. Lead = score after the last play at or before that time. Nothing later, because of garbage time.

## Secondary checks, all fixed now
1. The other two checkpoints.
2. Elo instead of the spread, on the same games and on 2003-04 to 2025-26. Elo: K 20, home edge 100, margin multiplier, 75% carry-over, settings from the project, not tuned, earlier games only.
3. No strength control, to show what goes wrong without it.
4. Regulation margin instead of final margin (overtime).
5. Each season on its own, and a straight-line trend over seasons.
6. Playoffs, separately.

## Data and exclusions
ESPN play-by-play and schedules from sportsdataverse. Drop games not completed, All-Star sides, fewer than four periods, no spread (main model only), or a play-by-play final score that disagrees with the schedule. Report every count. Halftime and end-Q3 scores checked against the separate quarter scores (2019-20 on).
2026-27 games are not used at all, so they stay a clean test.

## Intervals
95%, from 2,000 resamples of games within season. Repeat by resampling whole seasons; if that is wider, say so.

## Before real data
Run the same code on made-up games where the true slope is known, to show it recovers the truth.

Anything not listed here is exploratory and will be labelled so.
