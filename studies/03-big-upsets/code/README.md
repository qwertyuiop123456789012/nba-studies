# Big upsets study: code

Run in this order, from this folder. It needs numpy 2.0 or later, scipy, pandas and pyarrow. The runs used Python 3.13.18, numpy 2.5.3, scipy 1.18.1, pandas 3.0.5 and pyarrow 27.0.0. Data and outputs stay outside the repo.

| Script | What it does |
|---|---|
| `plan_sims.py` | Tests the plan's two decision rules on made-up games. The two tables in `plan.md` come from it. About two minutes on a quiet Mac. `q1` or `q2` runs one half. |
| `download.py <data>` | Downloads play-by-play, schedules and player box scores, 2012-13 to 2025-26. About 370 MB. Never 2026-27. The stamped lines (`lines.parquet`) come from study 01's download. |
| `test_count.py <data>` | Tests `count.py` on made-up players and margins. |
| `count.py <data> <out>` | Counts massive underdogs and builds the four groups for question 2. Saves no margin and no winner. |
| `analyse.py <data> <out> build` | Builds one table of games, kept outside the repo. Shows no result. |
| `test_analyse.py <data> <out> sums`, `q1`, `q2` or `rout` | Puts made-up margins through the same functions as the real run. The real margins are not loaded. One to two minutes each. |
| `analyse.py <data> <out> run` | The two planned tests and every planned secondary check. |
| `check_run.py <data> <out> raw` or `seeds` | The headline numbers again from the raw files with separate code, and the ranges again with other random redraws. |
| `after_skeptic.py <out>` | **Exploratory.** Tests added after the skeptic attacked the result: the curves on small spreads, curves with one more bend, and the average against the spread. |
| `power.py <data> <out> q1` or `q2` | What each test could find, with the real counts and made-up outcomes. About two minutes each. |

`plan_sims.py` guesses 1,230 games a season, how spreads are spread out, how often players are missing, a usual miss of 12.8 points against the line, and a random error of 1.8 points in each full-strength rating (2.5 and 3.0 in some rows). It is simpler than the plan in two ways: it uses 200 redraws in place of 2,000, and it does not build the full-strength rating. `power.py` also uses 200 redraws. It takes a rating error of 2 points.

## Choices the plan leaves open
Made before any result:
- **Matching the play-by-play with the final score:** by the highest score in the log, as in study 01's first build.
- **Home court** in the full-strength rating is fitted together with `L`, on all earlier seasons.
- **"Earlier games"** for a rating means games on earlier days.
- **Listed, not marked as out, but with no minutes recorded:** counted as available.

Made on 2026-12-29, after the made-up-game tests and before the real run:
- **Redraws for question 2** keep each game's group, rating and missing share as they are. Only the games in the two groups are redrawn.
- **Spreads of 10 to 11.5, stamped lines, and other cuts of question 2** use the same two middles as the main test. The repeat with players from the last 5 games is worked out again from the start, with its own middles.
- **Stamped lines, question 1:** the curves are the main ones, from the main spread below 12. The tested games are those where the stamped line is 12 or more. The file starts in 2020, so curves from stamped lines alone would leave few seasons to test.
- **Home and away underdogs** leave out neutral floors.
- **"Without April games"** means the month of April only, also in 2020-21, which ran into May.
- **Depth:** quality is Game Score per minute this season for this team, and the test has the same season constants and controls as the main one. The answer is given per usual step (one standard deviation) in quality.
- **Playoffs, question 1 only:** curves from regular seasons. Only whole seasons are redrawn.
- **Random seed** 20261228, set in the code before the run.

Changed on 2026-12-29, after the first real run and the skeptic's round:
- **The 88 games of the 2020 restart count as neutral** in `count.py`, as the plan says. The schedule file does not mark them. Everything was run again.
- **Two entries above are departures from the plan or close to one,** and are listed in `results.md`: the restart, and the curves used for the stamped-line repeat.
