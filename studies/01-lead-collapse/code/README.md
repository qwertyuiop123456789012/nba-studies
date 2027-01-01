# Lead-collapse study: code

The scripts are the original files from the study chat of 2026-12-26, unedited, except `v1_1_checks.py` and `v1_2_checks.py`, which were added on 2026-12-28 for papers v1.1 and v1.2. This README is new. Raw data and outputs are left out.

## Plans
- `prereg.md`: plan for H1, saved before any result.
- `prereg2.md`: plan for H2, H3 and the random walk, saved after H1 was known and before those results.

Project copies: `claude/study-lead-collapse-plan.md` and `claude/study-lead-collapse-plan-h2-h3.md`.

## Set-up
Run everything from this folder. Keep the scripts together, because they import each other.

```
mkdir -p data out
pip install numpy pandas pyarrow scipy statsmodels matplotlib nbformat nbconvert ipykernel
```

Versions used: Python 3.13.18, numpy 2.5.3, pandas 3.0.5, pyarrow 27.0.0, scipy 1.18.1, statsmodels 0.15.0, matplotlib 3.11.2.

**Data (about 600 MB).** There is no download script (see "Not included"). Run only the first code cell of `lead_collapse_step1.ipynb`, then the first code cell of `lead_collapse_step2.ipynb`. They fill `data/`.

The source files are live, so they may change. If they do, the numbers can move slightly.

## Run order

| # | Command | What it does | Needs | Writes |
|---|---|---|---|---|
| 1 | `python3 build.py` | One row per game: leads, margin, spread, Elo, data checks | `data/` | `out/games.parquet` |
| 2 | `python3 fake.py` | Tests the method on made-up games | | screen only |
| 3 | `python3 run.py` | H1 and its planned checks | 1 | `out/slopes.csv`, `up20.csv`, `by_season.csv` |
| 4 | `python3 stress.py` | Second implementation, closing lines, exploratory checks | 1 | screen only |
| 5 | `python3 chart.py` | Figure 1 | 1 | `out/lead_survival.png` |
| 6 | `python3 channels.py` | Team channels from earlier games, leak check | `data/` | `out/channels_asof.parquet`, `channels_loo.parquet` |
| 7 | `python3 tests.py` | H2, H3 and the random walk | 1, 6 | `out/six.csv`, `tests.json` |
| 8 | `python3 verify.py` | Rechecks 7, planted effects, exploratory extras. Runs `tests.py` again itself | 1, 6 | rewrites the outputs of 7 |
| 9 | `python3 fig2.py` | Figure 2 | 7 | `out/channel_coefficients.png` |
| 10 | `python3 r2.py` | Six channels against season net margin | 6 | screen only |
| 11 | `python3 v1_1_checks.py` | Planned numbers added in paper v1.1: dropped games, no strength control, up-20 intervals within season | 1 | screen only |
| 12 | `python3 v1_2_checks.py` | Unplanned numbers added in paper v1.2: win-rate interval, late over/unders, Cup finals, small and big leads, and the random walk's rival without a home-court constant | 1 | screen only |

`survival.py` holds shared functions for 2 to 5 and 11. Don't run it on its own. The whole list takes about 2 to 3 minutes once the data is there.

### Optional
- `mknb.py` and `mknb2.py` build the two notebooks from the scripts, without running them. **They overwrite the notebooks here.** `mknb2.py` alone does not give the exact step 2 notebook (see below).
- `cover.py` and `cover2.py` are the coverage checks made before the first plan. Run them inside the data folder: `cd data && python3 ../cover.py`. They also need `pbp_2027.parquet` and `sched_2027.parquet`, which the notebooks don't download.
- **`cover.py` stops with an error at line 8**, after printing its season table. The 2009-10 schedule has no `home_linescores` column. It is left as it was. Nothing depends on it.

## Check before packing
Scripts 1 to 10 were rerun in this order in a clean folder on the study's saved data. All ten output files matched the originals byte for byte.

Main numbers to expect:
- H1 halftime slope 0.748 (0.732 to 0.763), 16,847 games
- H2 possession effect 0.056 (-0.241 to 0.339), 5,906 games
- H3 interaction -0.0143 (-0.037 to 0.010), 7,302 games
- Random walk minus mean reversion, log loss 0.01373 (0.0091 to 0.0182), 3,690 games

## Not included
No script file is missing. These steps were typed as one-off commands and never saved as files, so they were not recreated:
1. The original download commands. The notebooks' first code cells fetch the same files, except the 2026-27 ones and `tb_2012.parquet`, which no result uses.
2. The first looks at column names, coverage and missing values.
3. A one-line patch to the step 2 notebook after `mknb2.py` made it. It added `load=orig` at the end of the channels cell, so that the leak check's altered data loader is not used later. The notebook here has the patch.
4. Earlier drafts that were fixed in place: `build.py` (its quarter-score check read nothing at first), and small label changes in `chart.py` and `fig2.py`. Only the final versions exist.

## About 2026-27
No estimate uses 2026-27. But `cover.py` and `cover2.py` did open its files, to count games and check spreads. They calculated no leads or results. The first paper, from before v1.0, said the season "was not opened", which was too strong. Since v1.0 the paper says the files were opened and that no result uses them.
