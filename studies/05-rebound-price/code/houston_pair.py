"""EXPLORATORY. Houston's share of its own live misses won back with Steven Adams and Alperen Sengun both on the floor, and how much of the team's lead
over the league average that lineup brings. The owner's prediction was written in ../results.md before this was first run.

python3 houston_pair.py     writes ~/nba-reruns/05-rebound-price/houston_pair.json. Needs study 07's floor files (oncourt.py).
w = the pair's share of the misses, r1 = won back with both on, r0 = without, all in percent. What the pair adds is w (r1 - r0). Garbage time is left out, and misses where the
ten players aren't known are left out. 95% intervals redraw Houston's games; the league average is held fixed.
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd

RUNS = Path("~/nba-reruns").expanduser(); O = [f"o{i}" for i in range(5)]


def one(y):
    f = pd.read_parquet(RUNS / f"07-rebound-credit/floor_{y}.parquet"); f = f[~f.garbage]
    n = pd.read_parquet(RUNS / f"03-big-upsets/data/player_{y}.parquet", columns=["athlete_id", "athlete_display_name", "team_id", "team_abbreviation"]).drop_duplicates(["athlete_id", "team_id"])
    hou = n[n.team_abbreviation == "HOU"]; name = lambda s: int(hou.athlete_id[hou.athlete_display_name.str.contains(s)].unique().item()); A, S = name("Steven Adams"), name("Alperen"); team = int(hou.team_id.iloc[0])   # noqa: E731
    league = 100 * f.groupby("team").oreb.mean(); every = f[f.team == team]; h = every[every.ok]; X = h[O].to_numpy(); a, s = (X == A).any(1), (X == S).any(1); on = a & s; got = h.oreb.to_numpy(float)
    T = pd.DataFrame({"g": h.game_id.to_numpy(), "x1": got * on, "n1": on * 1., "x0": got * ~on, "n0": ~on * 1.}).groupby("g").sum().to_numpy()

    def stat(t):
        x1, n1, x0, n0 = np.moveaxis(np.asarray(t, float), -1, 0); w = n1 / (n1 + n0); r1, r0 = 100 * x1 / n1, 100 * x0 / n0; add = w * (r1 - r0); lead = 100 * (x1 + x0) / (n1 + n0) - league.mean()
        return {"with both": r1, "without": r0, "difference": r1 - r0, "added to the team": add, "team": lead + league.mean(), "lead over the league": lead, "share of the lead": 100 * add / lead}
    d = stat(np.random.default_rng(5).multinomial(len(T), np.ones(len(T)) / len(T), 10000) @ T); e = stat(T.sum(0))
    out = {k: [float(e[k]), *map(float, np.nanpercentile(d[k], [2.5, 97.5]))] for k in e}
    gi = pd.factorize(h.game_id)[0]; W = np.random.default_rng(5).multinomial(gi.max() + 1, np.ones(gi.max() + 1) / (gi.max() + 1), 10000).astype(float)

    def rate(m):
        g = np.bincount(gi, got * m, gi.max() + 1); k = np.bincount(gi, m * 1., gi.max() + 1); return [100 * float(got[m].mean()), *map(float, np.nanpercentile(100 * (W @ g) / np.maximum(W @ k, 1), [2.5, 97.5]))]
    def versus(m, k):
        r = lambda z: (W @ np.bincount(gi, got * z, gi.max() + 1)) / np.maximum(W @ np.bincount(gi, z * 1., gi.max() + 1), 1)   # noqa: E731
        return [100 * float(got[m].mean() - got[k].mean()), *map(float, np.nanpercentile(100 * (r(m) - r(k)), [2.5, 97.5]))]
    return dict(pair_minus_adams_alone=versus(on, a & ~s), misses_all=len(every), misses_known=len(h), both=int(on.sum()), won=int(got[on].sum()), league=float(league.mean()), league_rank_of_team=int((league > league[team]).sum() + 1), games_with_pair=int((T[:, 1] > 0).sum()), share=100 * float(on.mean()),
                only_one={k: {"misses": int(m.sum()), "won back": rate(m)} for k, m in (("Adams, not Sengun", a & ~s), ("Sengun, not Adams", s & ~a), ("neither", ~a & ~s))}, **out)


if __name__ == "__main__":
    r = {str(y): one(y) for y in (2025, 2026)}; (RUNS / "05-rebound-price/houston_pair.json").write_text(json.dumps(r, indent=1)); print(json.dumps(r, indent=1))
