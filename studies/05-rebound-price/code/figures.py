"""The figures of paper 05, in two steps. No estimate is typed here or in the drawings.

1. Saved results of studies 04 and 05 in ~/nba-reruns (05 at full precision, from journal/precise.py) are written to figures/data/ as small tables.
2. figures/<name>.tex draws them, and each is also saved as figures/<name>.pdf.

python3 figures.py            everything (about a minute)
python3 figures.py data       step 1 only
python3 figures.py puzzle     step 1, then the named drawings
"""
import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent; STUDY = HERE.parent; STUDIES = HERE.parents[1]
sys.path[:0] = [str(STUDIES / "_template/journal"), str(STUDIES / "04-rebounding-value/code")]
from journal import build, interval, num, span, table, values      # noqa: E402
import v2_base as V                                                # noqa: E402
ARGS, sys.argv = sys.argv[1:], sys.argv[:1]                        # v2_puzzle reads argv as its number of draws
import v2_puzzle as ZZ                                             # noqa: E402

OUT = Path("~/nba-reruns/05-rebound-price").expanduser(); OLD = Path("~/nba-reruns/04-rebounding-value/out/v2").expanduser(); DATA = STUDY / "figures/data"
R = json.loads((OUT / "full/climbers.json").read_text()); P = json.loads((OLD / "price.json").read_text())["main"]; Z = json.loads((OLD / "puzzle.json").read_text())["main"]["C1_C2"]["both"]
NAMES = ["game", "swing", "bigpicture", "puzzle", "pairs", "climbers", "checks"]
MIL, HOU = 15, 10


def game():
    """Every live miss of the worked game, in order, by minutes played."""
    g = R["worked game"]; m = V.read([2025], garbage=None)[0]; m = m[(m.date == g["date"]) & ((m.team == HOU) | (m.opp == HOU))]; v = {}
    for side, q, key in (("h", m[m.team == HOU], "Houston's misses"), ("o", m[m.team != HOU], "opponent's misses")):
        k = g[key]; assert len(q) == k["live misses"] and q.oreb.sum() == k["won back"] and q.period.max() <= 4
        for got in (1, 0):
            table(DATA / f"game-{side}{got}.csv", [dict(t=float(12 * r.period - r.secs / 60)) for r in q[q.oreb == bool(got)].itertuples()])
        v.update({f"{side} n": k["live misses"], f"{side} won": k["won back"], f"{side} pts": k["points before the other team had the ball"], f"{side} pct": f"{100 * k['won back'] / k['live misses']:.0f}"})
    return v


def swing():
    a = P["A1"]; c = lambda v: f"{num(v[0], 2)} {span(v[1], v[2], 2)}"                                       # noqa: E731
    assert abs(a["a"][0] + a["b"][0] - a["u"][0] - a["S"][0]) < 1e-9      # checks the sum, not the labels
    return {**{k: num(a[k][0], 2) for k in "aubS"}, **{f"{k} ci": c(a[k]) for k in "aubS"}, "a-u": num(a["a"][0] - a["u"][0], 2)}


def bigpicture():
    """Partial regression plots: each percentage and net rating after season effects and the other percentage are taken out.

    By the Frisch-Waugh-Lovell theorem the slope through these points is exactly the slope in the regression with both percentages."""
    t0, own = ZZ.rows(); p = ZZ.panel(t0, own, V.MAIN); X = ZZ.percents(p)[0]; Y = ZZ.outcomes(p)[0]["net"][0]; T, S = Y.shape; ids = np.sort(t0.team.unique()); assert T * S == 510
    t = pd.DataFrame(dict(O=X[..., 0].ravel(), D=X[..., 1].ravel(), net=Y.ravel(), team=np.repeat(ids, S), season=np.tile(V.MAIN, T)))
    d = t[["O", "D", "net"]] - t.groupby("season")[["O", "D", "net"]].transform("mean"); res = lambda y, x: y - x * (x @ y) / (x @ x); v = {}                      # noqa: E731
    for c, o, name in (("O", "D", "OREB%"), ("D", "O", "DREB%")):
        x, y = res(d[c], d[o]), res(d.net, d[o]); b = (x @ y) / (x @ x); z = Z[name]["net"]; assert abs(b - z[0]) < 1e-9, (b, z)
        table(DATA / f"partial-{c}.csv", [dict(x=float(i), y=float(j)) for i, j in zip(x, y)]); v[f"slope {c}"] = num(z[0], 2, True); v[f"slope {c} ci"] = span(z[1], z[2], 2); e = 7.5
        v[f"line {c}"] = f"(axis cs:{-e},{-e * b:.3f}) -- (axis cs:{e},{e * b:.3f})"
        ix = [(n, t.index[(t.team == tm) & (t.season == s)][0]) for n, tm, s in (("Houston 2022--23", HOU, 2023), ("Milwaukee 2019--20", MIL, 2020))]
        table(DATA / f"named-{c}.csv", [dict(x=float(x[i]), y=float(y[i]), label=n) for n, i in ix])
        v.update({f"{n[:3]} {c}": f"{x[i]:.3f},{y[i]:.3f}" for n, i in ix})
    return v


def puzzle():
    """The same eight rows for both percentages, each in the order of the identity. 'own' is the end where that percentage is earned."""
    rows = [("Additional rebounds, average value", ["share"]), ("Other second-chance scoring", ["misses", "value", "second_leftover"]), ("Shooting accuracy", ["accuracy"]), ("Shot selection", ["shot_mix"]), ("Turnovers", ["turnovers"]), ("Free throws and other", ["free_throws", "first_leftover", "not_in_file"]), ("Opposite end of the court", None), ("Net rating", "net")]
    for c, name, end, other in (("O", "OREB%", "own", "defense"), ("D", "DREB%", "opp", "offense")):
        z = Z[name]; at, out = 0., []
        for i, (n, k) in enumerate(rows):
            keys = [other] if k is None else ["net"] if k == "net" else [f"{end} {q}" for q in k]; v = sum(z[q][0] for q in keys); s = 0. if k == "net" else at
            one = z[keys[0]] if len(keys) == 1 else None; w = interval(one) if one else dict(minus=0., plus=0.)
            out.append(dict(pos=i, label=n, left=float(s), right=float(s + v), minus=w["minus"], plus=w["plus"], est=num(v, 2, True), ci=span(one[1], one[2], 2) if one else "")); at = s + v
        assert abs(out[-2]["right"] - z["net"][0]) < 1e-9                                        # checks the sum, not the labels
        table(DATA / f"puzzle-{c}.csv", out); table(DATA / f"ci-{c}.csv", [r for r in out if r["ci"]])
    return {}


def pairs():
    L = [("First-chance offense", "own first chance"), ("Second-chance offense", "own second chance"), ("First-chance defense", "opp first chance"), ("Second-chance defense", "opp second chance"), ("Net rating", "net")]
    for c, k in (("h", "Houston"), ("m", "second pair")):
        table(DATA / f"pairs-{c}.csv", [dict(pos=i + (.4 if i == 4 else 0), label=n, a=float(R[k][q][0]), b=float(R[k][q][1]), change=num(R[k][q][1] - R[k][q][0], 1, True)) for i, (n, q) in enumerate(L)])
    return {}


def climbers():
    d = pd.read_parquet(OUT / "changes.parquet"); v = {"climbers": R["MAIN"]["climbers"], "changes": len(d)}; m = R["MAIN"]
    for c, h in (("O", "OREB%"), ("D", "DREB%")):
        x, y = d[f"d {h}"], d[f"rest {c}"]; top = x.rank(ascending=False) <= m["climbers"]; assert abs(x[top].mean() - m[h]["rise in the percentage (not adjusted)"][0]) < .01
        for k, w in (("top", top), ("rest", ~top)):
            table(DATA / f"climbers-{c}-{k}.csv", [dict(x=float(i), y=float(j)) for i, j in zip(x[w], y[w])])
        v[f"cut {c}"] = f"{x[top].min() - .02:.3f}"; v[f"mean {c}"] = f"{y[top].mean():.3f}"; v[f"end {c}"] = f"{x.max():.3f}"; v[f"mean label {c}"] = num(y[top].mean(), 1, True)
    L = [("Second chances, same end", "second chances, that end (not adjusted)"), ("Remaining components", "REST"), ("First-chance offense", "own first chances"), ("First-chance defense", "opponents' first chances"), ("Second chances, opposite end", "second chances, other end")]
    for c, h, s in (("O", "OREB%", -.13), ("D", "DREB%", .13)):
        table(DATA / f"climb-parts-{c}.csv", [dict(pos=i + (.3 if i else 0) + (.2 if i > 1 else 0), y=i + (.3 if i else 0) + (.2 if i > 1 else 0) + s, label=n, **interval(m[h][k])) for i, (n, k) in enumerate(L)])
    return v


CHECKS = [("Main comparison, 48 per group", "MAIN"), ("No adjustment for regression to the mean", "not adjusted"), ("Adjustment by prior net rating", "adjusted for last season's net rating"), ("Adjustment by net rating and second chances", "adjusted for net rating and second chances"), ("48 largest declines, sign reversed", "largest falls, sign turned"), ("Excluding 2012--13 and 2015--16", "without 2012-13 and 2015-16"),
          ("Selection and outcome on separate games", "picked on one half, measured on the other"), ("24 largest increases", "top 24"), ("96 largest increases", "top 96"), ("Later seasons, 9 per group", "later seasons, 9 climbers")]


def checks():
    rows = [dict(pos=i + (.5 if i else 0) + (.5 if i == 9 else 0), label=n, kind="main" if not i else "in" if R[k]["GAP"][1] <= 0 else "out", **interval(R[k]["GAP"]), est=num(R[k]["GAP"][0], 1, True), ci=span(R[k]["GAP"][1], R[k]["GAP"][2])) for i, (n, k) in enumerate(CHECKS)]
    table(DATA / "checks.csv", rows); [table(DATA / f"checks-{k}.csv", [r for r in rows if r["kind"] == k]) for k in ("main", "out", "in")]; return {}


def tables():
    f = lambda v, d=1: f"{num(v[0], d, True)} & {span(v[1], v[2], d)}"; m = R["MAIN"]                       # noqa: E731
    L = [("Rebounding percentage (points)", "rise in the percentage (not adjusted)"), ("Second-chance scoring, same end", "second chances, that end (not adjusted)"), ("Net rating", "net rating (not adjusted)"), None, ("Remaining components, adjusted", "REST"), ("\\quad First-chance offense", "own first chances"), ("\\quad First-chance defense", "opponents' first chances"), ("\\quad Second chances, opposite end", "second chances, other end")]
    (DATA / "tab-climb.tex").write_text("\n".join("\\addlinespace" if r is None else f"{r[0]} & {f(m['OREB%'][r[1]])} & {f(m['DREB%'][r[1]])} \\\\" for r in L) + "\n")
    (DATA / "tab-checks.tex").write_text("\n".join(f"{n} & {f(R[k]['OREB%']['REST'], 2)} & {f(R[k]['DREB%']['REST'], 2)} & {f(R[k]['GAP'], 2)} \\\\" + ("\n\\addlinespace" if not i else "") for i, (n, k) in enumerate(CHECKS)) + "\n")
    L = [("Net rating", "net"), None, ("First-chance offense", "own first chance"), ("\\quad Shooting accuracy", "own accuracy"), ("\\quad Shot selection", "own shot_mix"), ("\\quad Turnovers", "own turnovers"), ("\\quad Free throws", "own free_throws"), ("Second-chance offense", "own second chance"), None,
         ("First-chance defense", "opp first chance"), ("\\quad Shooting accuracy", "opp accuracy"), ("\\quad Shot selection", "opp shot_mix"), ("\\quad Turnovers", "opp turnovers"), ("\\quad Free throws", "opp free_throws"), ("Second-chance defense", "opp second chance")]
    (DATA / "tab-parts.tex").write_text("\n".join("\\addlinespace" if r is None else f"{r[0]} & {f(Z['OREB%'][r[1]], 2)} & {f(Z['DREB%'][r[1]], 2)} \\\\" for r in L) + "\n"); return {}


if __name__ == "__main__":
    DATA.mkdir(parents=True, exist_ok=True); v = {}
    for f in (game, swing, bigpicture, puzzle, pairs, climbers, checks, tables):
        v.update(f())
    values(DATA / "values.tex", v); a = ARGS
    if a != ["data"]:
        build(STUDY, a or NAMES)
