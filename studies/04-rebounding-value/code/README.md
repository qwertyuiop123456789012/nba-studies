# Rebounding value study: code

Run in this order, from this folder. Data and outputs stay outside the repo: `<data>` and `<out>` are folders you choose. It needs numpy, pandas, pyarrow and scipy.

| Script | What it does |
|---|---|
| `plan_math_check.py`, `link_check.py`, `rank_interval_check.py` | Tested the plan's arithmetic on made-up leagues before the plan was locked. No real result. |
| `download.py <data>` | Downloads play-by-play and box scores. |
| `build.py <data>` | Rebuilds every live miss, rebound and possession from the play-by-play. |
| `check_rebounds.py <data>` | Compares the rebounds with the box scores and lists the games to drop. |
| `hand_read.py <data>` | Prints 50 random misses with their play text, to be read by hand. |
| `sizes.py` | The real numbers of games and misses and the real spreads between teams, for the made-up seasons. |
| `made_up.py`, `made_up_ranks.py` | Made-up seasons with planted answers: does the arithmetic find them, and how often would each verdict be reached? |
| `common.py` | The arithmetic shared by the made-up seasons and the real run. |
| `result.py <data> <out> main`, `repeats`, `graph`, `extra` or `heldout` | The planned results. `heldout` was run after the main result. |
| `extra.py` | The planned descriptive checks, used by `result.py`. |
| `teams.py` | The team rankings, their intervals and the five weights. |
| `exploratory.py` | **Exploratory.** Added after the result was seen. |
| `after_skeptic.py <out>` | **Exploratory.** After the skeptic's first round: how badly the method fails on a cost that is also paid after made shots, and the test's odds with the real data's noise. |
| `split_check.py <data> <out> 200` | **Exploratory.** After the second build: the main result over 200 random ways of splitting the games. |
| `after_round2.py <data> <out> <second build's folder>` | **Exploratory.** After the skeptic's second round: missing ranges, and tests of why the two builds differ. |
| `paper_files.py <data> <out> ../generated` | Writes the paper's tables and figures from the saved results, so no number is copied by hand. |

**Version 2 of the paper (all exploratory).** Predictions are in `../exploration-v2.md`. These need the outputs above, and read `~/nba-reruns/04-rebounding-value` unless told otherwise. Results go to `<out>/v2/`.

| Script | What it does |
|---|---|
| `v2_base.py` | Shared loader: misses, possessions, box scores, and the main and later seasons. |
| `v2_courtmap.py` | Where each miss was taken, for the court map. |
| `v2_price.py` | Part A: what a rebound is worth, by situation, place and season. |
| `v2_production.py` | Part B: offense against defense, skill against luck, chances against share. |
| `v2_puzzle.py` | Part C: why net rating goes with one percentage and not the other, the league, and single games. Holds the corrected first-chance figure. |
| `v2_players.py` | Part D: how much of a player's rebounding the team keeps. Needs the player box scores of study 03. |
| `v2_tracking.py` | Part E: contested and uncontested rebounds. Needs two tables from the repo's `tracking/` tool. |
| `v2_causes.py` | Part F: what else changes when a big rebounder sits, and the scoreboard check. Run after `v2_puzzle.py`. `v2_causes_check.py` checks it with simpler code and shuffled dates |
| `v2_chasing.py` | Section 14: what sending one more player must win to pay, and how much the public player positions could detect. Not a test |
| `series_check.py slopes`, `houston` or `counts` | **Exploratory.** The checks behind `docs/rebounding-series-plan.md`. Run after `v2_puzzle.py` |
| `v2_figures.py <out> ../figures` | Draws the paper's version 2 figures from the saved results. |

Each script's first lines say exactly how to run it. The choices the plan left open are listed in `results.md`, under "Before any result".
