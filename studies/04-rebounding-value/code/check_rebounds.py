"""Check the rebuilt rebounds against the official box scores, by season, and list the games to drop.

A game is dropped (plan, "Data and exclusions") if it has no box score, or if its rebuilt final score or either
team's player-credited offensive rebounds differ from the box score by more than 2.
Writes <data>/built/dropped.csv. Prints counts only: no link between rebounds and points.

Run: python3 check_rebounds.py ~/nba-reruns/04-rebounding-value/data [first year] [last year]
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from build import CUP_FINALS


def box(data, y):
    b = pd.read_parquet(data / f"tb_{y}.parquet", columns=["game_id", "team_id", "team_score", "offensive_rebounds"])
    for c in b.columns:
        b[c] = pd.to_numeric(b[c], errors="coerce")
    return b.dropna(subset=["game_id", "team_id"]).astype({"game_id": int, "team_id": int})


def check(data, y):
    g = pd.read_parquet(data / f"built/game_{y}.parquet"); c = pd.read_parquet(data / f"built/credited_{y}.parquet"); b = box(data, y)
    g["game_id"] = g.game_id.astype(int); c["game_id"] = c.game_id.astype(int)
    long = pd.concat([g[["game_id", "date", "home", "ph", "sh"]].set_axis(["game_id", "date", "team", "pts", "shown"], axis=1),
                      g[["game_id", "date", "away", "pa", "sa"]].set_axis(["game_id", "date", "team", "pts", "shown"], axis=1)])
    t = long.merge(c, on=["game_id", "team"], how="left").merge(b, left_on=["game_id", "team"], right_on=["game_id", "team_id"], how="left")
    t["pbp_oreb"] = t.pbp_oreb.fillna(0)
    t["no_box"] = t.team_score.isna() | t.offensive_rebounds.isna()
    t["score_off"] = (t.pts - t.team_score).abs() > 2
    t["oreb_off"] = (t.pbp_oreb - t.offensive_rebounds).abs() > 2
    t["cup"] = t.date.isin(CUP_FINALS)
    k = t.groupby("game_id")[["no_box", "score_off", "oreb_off", "cup"]].any()
    bad = k[k.any(axis=1)].reset_index(); bad["season"] = y
    ok = t[~t.no_box]
    return dict(season=y, games=len(k), no_box=int(k.no_box.sum()), score_off=int(k.score_off.sum()), oreb_off=int((k.oreb_off & ~k.no_box).sum()), cup_final=int(k.cup.sum()),
                dropped=len(bad), dropped_pct=round(100 * len(bad) / len(k), 1), same_oreb=f"{(ok.pbp_oreb == ok.offensive_rebounds).mean():.1%}",
                oreb_ratio=round(ok.pbp_oreb.sum() / ok.offensive_rebounds.sum(), 4), same_score=f"{(ok.pts == ok.team_score).mean():.1%}"), bad


if __name__ == "__main__":
    data = Path(sys.argv[1]).expanduser(); a, z = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (2007, 2023)
    rows, bads = zip(*[check(data, y) for y in range(a, z + 1)])
    print(pd.DataFrame(rows).to_string(index=False))
    f = data / "built/dropped.csv"; old = pd.read_csv(f) if f.exists() else pd.DataFrame(columns=["season"])
    pd.concat([old[~old.season.between(a, z)], *bads]).to_csv(f, index=False)
    print("\nOREB% by the live-miss rule, and the kinds of miss, after dropping those games")
    out = []
    for y in range(a, z + 1):
        m = pd.read_parquet(data / f"built/miss_{y}.parquet", columns=["game_id", "kind", "kind_words", "dist", "oreb", "named", "garbage", "garbage_file", "right_side"])
        m = m[~m.game_id.astype(int).isin(set(bads[y - a].game_id))]
        n = m.game_id.nunique()
        out.append(dict(season=y, games=n, misses_a_team_game=round(len(m) / n / 2, 1), right_side=round(100 * m.right_side.mean(), 1), missed_twos_24ft=int(((m.kind == 1) & (m.dist >= 24)).sum()), oreb_pct=round(100 * m.oreb.mean(), 2), oreb_pct_players=round(100 * m[m.named].oreb.mean(), 2),
                        **{k: round(100 * (m.kind == i).mean(), 1) for i, k in enumerate(["rim", "other_two", "three", "free_throw"])},
                        rim_by_words=round(100 * (m.kind_words == 0).mean(), 1), **{"oreb_" + k: round(100 * m[m.kind == i].oreb.mean(), 1) for i, k in enumerate(["rim", "other_two", "three", "free_throw"])},
                        garbage=round(100 * m.garbage.mean(), 1), garbage_file=round(100 * m.garbage_file.mean(), 1)))
    print(pd.DataFrame(out).to_string(index=False))
