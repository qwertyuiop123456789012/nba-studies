"""What else changed for the teams whose rebounding percentage jumped? The new part of paper A. Uses study 04's tables and code.

python3 climbers.py        only after ../plan.md is locked. Writes <out>/climbers.json. The first run takes a few seconds
"""
import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(HERE.parent / "04-rebounding-value/code")); sys.argv = sys.argv[:1]
import build as bld             # noqa: E402
import v2_base as V             # noqa: E402
import v2_puzzle as Z           # noqa: E402

OUT = Path("~/nba-reruns/05-rebound-price").expanduser(); PARTS = ["own first chance", "own second chance", "opp first chance", "opp second chance"]; HOUSTON = 10
NAME = {}


def changes(t, own, yrs):
    """One row per team and pair of seasons. All against the league average of the season. A plus is always good for the team."""
    p = Z.panel(t, own, yrs); r, _ = Z.outcomes(p); X = Z.percents(p)[0]; teams = np.sort(t[t.season.isin(yrs)].team.unique()); rel = lambda a: a - a.mean(0)
    v = {"OREB%": rel(X[..., 0]), "DREB%": rel(X[..., 1]), "net": rel(r["net"][0]), **{k: rel(r[k][0]) for k in PARTS}}
    one = pd.concat([pd.DataFrame({k: a[:, j] for k, a in v.items()}).assign(team=teams, season=y) for j, y in enumerate(yrs)]); two = one.assign(season=one.season + 1)
    d = one.merge(two, on=["team", "season"], suffixes=("", "_before")); d = d.assign(**{"d " + k: d[k] - d[k + "_before"] for k in v})
    d["rest O"], d["rest D"] = d["d net"] - d["d own second chance"], d["d net"] - d["d opp second chance"]
    d["rest O_before"], d["rest D_before"] = d["net_before"] - d["own second chance_before"], d["net_before"] - d["opp second chance_before"]; return one, d


REST = ["own first chance", "opp first chance"]


def group(d, side, k, sign=1, adjust="rest", pick=None):
    """The k largest rises (or falls, sign -1). `rest` has what a team whose rest was as good or bad the season before would do taken off."""
    c = pick or ("d OREB%" if side == "O" else "d DREB%"); own = "d own second chance" if side == "O" else "d opp second chance"; other = "d opp second chance" if side == "O" else "d own second chance"
    o = np.argsort(-sign * d[c].to_numpy(), kind="stable"); g, r = d.iloc[o[:k]], d.iloc[o[k:]]; last = {"rest": [f"rest {side}_before"], "net": ["net_before"], "both": ["net_before", own[2:] + "_before"], None: []}[adjust]
    Q = lambda x: np.column_stack([np.ones(len(x)), x[last]]); v = lambda n: g[n].mean() - (float((Q(g) @ np.linalg.lstsq(Q(r), r[n], rcond=None)[0]).mean()) if last else 0)     # noqa: E731
    return sign * np.array([v("rest " + side), v("d own first chance"), v("d opp first chance"), v(other), g[c].mean(), g["d net"].mean(), g[own].mean(), g["net_before"].mean() * sign])


LABEL = ["REST", "own first chances", "opponents' first chances", "second chances, other end", "rise in the percentage (not adjusted)", "net rating (not adjusted)", "second chances, that end (not adjusted)", "net rating the season before"]


def interval(d, share=.1, sign=1, adjust="rest", pick=(None, None), B=2000):
    """Both ends and the gap (defense minus offense), from the same redraws."""
    k = round(len(d) * share); f = lambda x: np.stack([group(x, s, k, sign, adjust, p) for s, p in zip("OD", pick)]); e = f(d); r = np.random.default_rng(5); iv = []      # noqa: E731
    for col in ("team", "season"):
        g = {a: b for a, b in d.groupby(col)}; u = list(g); iv.append(np.stack([f(pd.concat([g[u[i]] for i in r.integers(0, len(u), len(u))])) for _ in range(B)]))
    def show(v, x):
        lo, hi = max((np.percentile(z, [2.5, 97.5]) for z in x), key=lambda a: a[1] - a[0]); return [round(float(q), 2) for q in (v, lo, hi)]
    out = {"climbers": k, "GAP": show(e[1, 0] - e[0, 0], [v[:, 1, 0] - v[:, 0, 0] for v in iv])}
    for j, h in enumerate(("OREB%", "DREB%")):
        out[h] = {n: show(e[j, i], [v[:, j, i] for v in iv]) for i, n in enumerate(LABEL)}
    return out


def split_halves(t, own):
    """Two rows per change: percentages from one half of the games, everything else from the other half."""
    p = Z.panel(t, own, V.MAIN); r, _ = Z.outcomes(p); X = Z.percents(p); teams = np.sort(t[t.season.isin(V.MAIN)].team.unique()); rel = lambda a: a - a.mean(0); out = []      # noqa: E731
    for a, b in ((1, 2), (2, 1)):
        sec = {k: rel(r[k][a]) for k in ("own second chance", "opp second chance")}; v = {"pick O": rel(X[a][..., 0]), "pick D": rel(X[a][..., 1]), "net": rel(r["net"][b]), **{k: rel(r[k][b]) for k in PARTS}}; early = rel(r["net"][a])          # the season before is judged on the picking half
        for j in range(1, len(V.MAIN)):
            q = pd.DataFrame({("d " + k if k[:4] != "pick" else k): x[:, j] - x[:, j - 1] for k, x in v.items()}).assign(team=teams, season=V.MAIN[j], net_before=early[:, j - 1], **{k + "_before": x[:, j - 1] for k, x in sec.items()}); out.append(q)
    d = pd.concat(out, ignore_index=True); d["rest O"], d["rest D"] = d["d net"] - d["d own second chance"], d["d net"] - d["d opp second chance"]
    d["rest O_before"], d["rest D_before"] = d["net_before"] - d["own second chance_before"], d["net_before"] - d["opp second chance_before"]; return d


def worked():
    """Houston's 2024-25 game with the most live misses won back, all minutes counted. The earlier one if two tie."""
    m, _ = V.read([2025], garbage=None); g = m[(m.team == HOUSTON) & m.oreb].groupby(["date", "game_id"]).size().reset_index(name="won").sort_values(["won", "date"], ascending=[False, True]).iloc[0]; k = m[m.game_id == g.game_id]
    b = V.box([2025]); b = b[(b.game_id.astype(int) == int(g.game_id)) & (b.team == HOUSTON)].iloc[0]; out = {"date": g.date, "score": [int(b.pts), int(b.opp_pts)], "opponent": NAME[b.opp], "home": b.team_home_away == "home"}
    p = pd.read_parquet(V.DATA / "built/poss_2025.parquet"); p = p[p.game_id.astype(int) == int(g.game_id)]
    once = lambda q: int(sum(r.pts - r.first_pts for r in {c.name: c for c in (p[(p.team == x.team) & (p.period == x.period) & (p.secs >= x.secs)].nsmallest(1, "secs").iloc[0] for x in q[q.oreb].itertuples())}.values()))      # corrected 2026-12-31: each possession once, however many rebounds it had
    for nm, q in (("Houston's misses", k[k.team == HOUSTON]), ("opponent's misses", k[k.team != HOUSTON])):
        out[nm] = {"live misses": len(q), "won back": int(q.oreb.sum()), "points before the other team had the ball": once(q), "other team's points on the next trip, after misses not won back": int(q[~q.oreb].opp_pts.sum())}
    return out


def main():
    assert json.loads((HERE / "study.json").read_text())["locked_plans"], "lock the plan first"
    t, own = Z.rows(); one, d = changes(t, own, V.MAIN); both, late = changes(t, own, V.MAIN[-1:] + V.LATER); tb = pd.read_parquet(V.DATA / "tb_2025.parquet"); NAME.update(dict(zip(tb.team_id, tb.team_display_name))); res = {"changes": len(d), "sd of the change in net rating": round(float(d["d net"].std()), 2)}
    bad = d.season.isin([2013, 2014, 2016, 2017]); halves = split_halves(t, own)
    res.update({"MAIN": interval(d), "not adjusted": interval(d, adjust=None), "adjusted for last season's net rating": interval(d, adjust="net"), "adjusted for net rating and second chances": interval(d, adjust="both"), "top 24": interval(d, .05), "top 96": interval(d, .2), "largest falls, sign turned": interval(d, sign=-1), "without 2012-13 and 2015-16": interval(d[~bad]),
                "picked on one half, measured on the other": interval(halves, pick=("pick O", "pick D")), "later seasons, 9 climbers": interval(late)})
    for h in ("OREB%", "DREB%"):
        k = "d " + h; res["largest rises in " + h] = [{"team": NAME[r.team], "season": int(r.season), **{c: round(float(r[c]), 1) for c in [k, "d net", *("d " + p for p in PARTS)]}} for _, r in d.nlargest(8, k).iterrows()]
    O, D = d.nlargest(48, "d OREB%"), d.nlargest(48, "d DREB%"); five = d.groupby("season")["d OREB%"].rank(ascending=False) <= 5; p = Z.panel(t, own, V.MAIN); X = np.diff(Z.percents(p) - Z.percents(p).mean(1, keepdims=True), axis=2)
    res["bookkeeping"] = {"in both groups": len(set(O.index) & set(D.index)), "OREB% climbers in study 04's yearly top fives": int(five[O.index].sum()), "share of one-season changes that is real, OREB% and DREB%": [round(float((lambda c: 2 * c / (1 + c))(np.corrcoef(X[1][..., i].ravel(), X[2][..., i].ravel())[0, 1])), 2) for i in (0, 1)]}
    top = d.nlargest(1, "d DREB%").iloc[0]; res["second pair"] = {"team": NAME[top.team], "season": int(top.season), **{c: [round(float(top[c + "_before"]), 1), round(float(top[c]), 1)] for c in ["OREB%", "DREB%", "net", *PARTS]}}
    every, _ = changes(t, own, V.MAIN + V.LATER); h = every[every.team == HOUSTON].set_index("season"); res["Houston"] = {c: [round(float(h.loc[y, c]), 1) for y in (2023, 2025)] for c in ["OREB%", "DREB%", "net", *PARTS]}
    res["worked game"] = worked(); OUT.mkdir(parents=True, exist_ok=True); (OUT / "climbers.json").write_text(json.dumps(res, indent=1, default=str)); d.to_parquet(OUT / "changes.parquet"); print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
