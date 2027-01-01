# Ceiling study: scripts

The code behind `claude/study-ceiling-third-run.md`. The scripts are the final versions used for that write-up, unchanged, except `v1_1_checks.py`, `v2_0_checks.py` and `s14_league_average.py`, which were added on 2026-12-28 for papers v1.1 and v2.0. `PREREGISTRATION.md` was saved at 20:09:05 UTC on 2026-12-26, before any result. Its SHA-256 is `b947f12cd2281058531b5d10d031791c58a158891132063303fe8494ceaae517`.

No data is included. `get.sh` downloads the raw files (about 250 MB).

## Set up, once
From inside this folder. The study used commit `d52d83b` of nba-daily, so take those exact files. This copies them here and changes nothing in the repo.

    git -C ~/Documents/GitHub/nba-daily archive d52d83b pipeline data | tar -x
    mkdir -p raw leak
    python3 -m venv .venv
    source .venv/bin/activate
    pip install pandas numpy scipy scikit-learn pyarrow matplotlib

In a new Terminal window, run the `source` line again first.

## Run order

| | Command | What it does |
|---|---|---|
| 1 | `bash get.sh` | Downloads raw data |
| 2 | `python3 pipeline/zones.py raw` | Shot zones |
| 3 | `python3 pipeline/impact.py raw --history --no-download` | Player ratings as they stood at each date |
| 4 | `python3 s0_reproduce.py` | Reproduces the known 0.583 and 0.578 |
| 5 | `python3 s1_features.py raw feats.parquet` | Builds every pre-game input |
| 6 | `python3 s2_ladder.py` | Part 3, the information ladder |
| 7 | `python3 s2b_prev.py` | Explains the previous-lineup score |
| 8 | `python3 s3_hindsight.py` | Part 2, hindsight ratings (upper limit) |
| 9 | `python3 s4_tests.py` | C1, C2, C3 |
| 10 | `python3 s5_variance.py` | Part 1A, luck from ratings (slow) |
| 11 | `python3 s12_truth.py` | Checks step 10 on made-up seasons (slow) |
| 12 | `python3 s6_sim.py` | Part 1B, simulated possessions |
| 13 | `python3 s7_vegas_curve.py` | Parts 4 and 5 |
| 14 | `python3 s9_shortlist.py` | Part 6 sizes, and main scores a second way |
| 15 | `python3 s8_leak.py` | Leak test: rewrites one game and rebuilds (slow) |
| 16 | `python3 s8b_leak.py` | Reads the leak test, leaving out the rewritten game |
| 17 | `python3 s11_convert.py` | Why a plain bell curve was too gloomy |
| 18 | `python3 s10_floor.py` | Best possible scores |
| 19 | `python3 s13_chart.py` | Draws the chart |
| 20 | `python3 v1_1_checks.py` | Numbers added in paper v1.1: how the rating settings were chosen, line times, winners without pick'em games, and the best score if luck were smaller |
| 21 | `python3 v2_0_checks.py` | Numbers added in paper v2.0: C2 by a second method, the best score over luck's own interval, and the learning curve as planned |
| 22 | `python3 s14_league_average.py` | Rebuilds the player ratings with the season before's league averages, to size the leak from later games. Works in its own folder, `lgavg/` |

`common.py` holds shared scoring code. The others import it, so don't run it.

## Good to know
- Keep this order. Later steps read files that earlier ones save. The numbers in the file names are not the run order.
- `get.sh` fetches the newest files. ESPN data can be corrected later, so results may move slightly.
- Three numbers are typed in, not read from earlier steps: the 0.5745 point in `s13_chart.py`, the margin of error (1.95) in `s10_floor.py`, which came from step 11, and Vegas's 0.5783 and 0.6934 in the same file.
- `s5`, `s6`, `s7`, `s8`, `s10` and `s13` were edited while the study ran. Only the final versions exist. The one that matters: the first `s10_floor.py` used a plain bell curve and failed its check against Vegas. `s11_convert.py` shows why.
