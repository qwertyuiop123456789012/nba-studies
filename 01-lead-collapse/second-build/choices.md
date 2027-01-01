# Choices made where the plan is open

Written before any lead or slope was calculated. Only column names, coverage, spread availability and play order had been looked at.

1. **Which spread.** `home_team_spread` inside the ESPN play-by-play files (positive = home team favoured, checked against `home_favorite`). It covers every season in the main model. The plan names only ESPN data. `lines.parquet` covers only mid-2020 on, so mixing it in would change the source partway. It is not used in the main numbers, not even to fill gaps. A side run using it where available will show how much this matters.
2. **Regular season.** `season_type` = 2 in the schedule. This keeps the NBA Cup finals (2023-24 on), which ESPN files under 2 and the plan does not exclude. Play-in games (type 5) are left out.
3. **Season label.** File year: 2013 means 2012-13. Seasons 2013 to 2026.
4. **All-Star sides.** Any game where a team's ESPN id is not 1 to 30, or the schedule type is ALLSTAR.
5. **Order of the drops.** Not completed, All-Star, no play-by-play, fewer than four periods, final score mismatch, no spread. Each game is counted under the first reason that applies.
6. **"Last play".** Last row by `order_index` (the files' own play order), among rows in an earlier period or with the clock at or above the checkpoint. A play at exactly 6:00 counts. Halftime = last row of period 2 or earlier. End of Q3 = last row of period 3 or earlier. If the running score is out of order, the last row is still used; a side count compares it with the highest score so far.
7. **Final score.** The schedule's score. The play-by-play final is its last row, and both teams' scores must match.
8. **Season constant.** One per season, by subtracting season averages (the same as one dummy per season).
9. **Up 20.** Games from the main model with a halftime lead of 16 to 24 inclusive, either side. Final margin and spread are flipped to the leader's side. Season dummies are centred on their average over these games, so the constant is for the average game, not the average season. A home-court term is not added, because the plan does not list one and the spread already includes it.
10. **Intervals.** Percentile method, 2.5% and 97.5%, 2,000 resamples, seed 20261228. Within season: each season keeps its own number of games. For up 20, the 16-to-24 games themselves are resampled within season. Whole seasons: 14 seasons drawn with replacement; a season drawn twice counts twice.
11. **Scope.** Only the numbers in `wanted.json`, plus the plan's quarter-score check and drop counts. The other secondary checks are not rebuilt.
