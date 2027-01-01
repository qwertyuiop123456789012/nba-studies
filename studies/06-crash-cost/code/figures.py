"""The figures of paper 06, in two steps. No estimate is typed here or in the drawings.

1. Saved results in ~/nba-reruns/06-crash-cost (the full/ files, at full precision, from journal/precise.py) are written to figures/data/ as small tables.
2. figures/<name>.tex draws them, and each is also saved as figures/<name>.pdf.

python3 figures.py            everything (about a minute)
python3 figures.py data       step 1 only
python3 figures.py opening    step 1, then the named drawings
"""
import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent; STUDY = HERE.parent; ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / "studies/_template/journal"), str(HERE), str(ROOT / "tracking")]
from journal import build, interval, num, span, table, values      # noqa: E402
import camera_match as C                                           # noqa: E402
import crash as K                                                  # noqa: E402

OUT = Path("~/nba-reruns/06-crash-cost").expanduser(); DATA = STUDY / "figures/data"; MOVE = ROOT / "data/tracking/tables/movement"
R = json.loads((OUT / "full/crash.json").read_text()); X = json.loads((OUT / "full/explore.json").read_text())
NAMES = ["opening", "framework", "balance", "ledger", "steps", "checks", "spots"]
PLAYS = {"a": ("0021500013", 519, "2015-10-28_SAS_at_OKC"), "b": ("0021500069", 523, "2015-11-04_LAC_at_GSW")}


def opening():
    """Every player's measured path from the release to the ball's arrival at the rim, in feet from the basket."""
    v, rows = {}, []; [f.unlink() for f in DATA.glob("path-*.dat")]
    for k, (game, action, file) in PLAYS.items():
        s = pd.read_parquet(OUT / "shots.parquet").query("game == @game and action == @action").iloc[0]
        p = pd.read_parquet(OUT / "players.parquet").query("game == @game and action == @action").set_index("player")
        who = pd.read_parquet(MOVE / f"{file}_players.parquet").set_index("PLAYER_ID").PLAYER_NAME
        m = pd.read_parquet(MOVE / f"{file}.parquet", columns=["PERIOD", "TIME_MS", "PLAYER_ID", "X", "Y"]); t = m.TIME_MS / 1000
        m = m[(m.PERIOD == s.period) & (t >= s.release - .001) & (t <= s.release + s.flight + .001)].drop_duplicates(["TIME_MS", "PLAYER_ID"])
        ball = m[m.PLAYER_ID == -1]; h = C.HOOPS[np.linalg.norm(C.HOOPS - ball[["X", "Y"]].to_numpy()[-1], axis=1).argmin()]; way = 1 if h[0] < 47 else -1
        m = m.assign(up=(m.X - h[0]) * way, across=(m.Y - h[1]) * way)
        go = K.went(np.hypot(p.x0, p.y0), np.hypot(p.x1, p.y1)) & (p.offense == 1) & (p.shooter == 0)
        for i, r in p.iterrows():
            q = m[m.PLAYER_ID == i].sort_values("TIME_MS"); assert abs(q.up.iloc[0] - r.x0) < .1 and abs(q.across.iloc[-1] - r.y1) < .1
            role = "shooter" if r.shooter else "crash" if go[i] else "stay" if r.offense else "def"
            (DATA / f"path-{k}-{i}.dat").write_text("".join(f"{a:.2f} {b:.2f}\n" for a, b in zip(q.across, q.up)))
            rows.append(dict(panel=k, role=role, name=(lambda s: s if s.endswith(" Green") else s.split(" ", 1)[1])(who[i]), file=f"path-{k}-{i}", x0=f"{r.y0:.2f}", y0=f"{r.x0:.2f}", x1=f"{r.y1:.2f}", y1=f"{r.x1:.2f}", moved=f"{np.hypot(r.x1 - r.x0, r.y1 - r.y0):.1f}", closer=f"{np.hypot(r.x0, r.y0) - np.hypot(r.x1, r.y1):.1f}"))
        v[f"flight {k}"] = f"{s.flight:.1f}"
    for k in PLAYS:                                                                      # one drawing command per player
        q = [r for r in rows if r["panel"] == k]; order = ["def", "stay", "shooter", "crash"]; q.sort(key=lambda r: order.index(r["role"]))
        (DATA / f"play-{k}.tex").write_text("".join(f"\\player{{{r['role']}}}{{{r['name']}}}{{{r['file']}}}{{{r['x0']}}}{{{r['y0']}}}{{{r['x1']}}}{{{r['y1']}}}\n" for r in q))
    table(DATA / "opening.csv", rows); return v


def balance():
    """Raw averages by number crashing. Intervals treat shots as independent, for the picture only."""
    d, _, _ = K.study(); d["k"] = d.n.clip(upper=3); g = R["raw averages"]; n = d.groupby(["made", "k"]).size()
    for made, nm in ((0, "miss"), (1, "make")):
        rows = []
        for k in range(4):
            e = d[(d.made == made) & (d.k == k)]; s = g[f"{nm} {k}"]; assert len(e) == s["shots"] and abs(e.next.mean() - s["next"]) < 1e-3
            p = s["oreb"]; rows.append(dict(k=k, shots=len(e), share=100 * len(e) / n[made].sum(), oreb=100 * p, orebci=196 * (p * (1 - p) / len(e)) ** .5, next=s["next"], nextci=1.96 * e.next.std() / len(e) ** .5))
        table(DATA / f"balance-{nm}.csv", rows)
    return {}


def ledger():
    m, x, q = R["MAIN"], X["per jump shot"], R["MAIN"]["q"]; neg = lambda z, w: [-w * z[0], -w * z[2], -w * z[1]]                       # noqa: E731
    gain, mi, mk, net = x["reward"], neg(m["misses: opponent's next trip"], q), neg(m["makes: opponent's next trip"], 1 - q), x["V"]
    assert abs(gain[0] + mi[0] + mk[0] - net[0]) < 2e-4                                     # the identity, in unrounded numbers: it checks the sum, not the labels
    rows, at = [], 0
    for i, (n, v, run) in enumerate([("Second-chance points", gain, 1), ("Opponent points after misses", mi, 1), ("Opponent points after makes", mk, 1), ("Net points, $V$", net, 0)]):
        s = at if run else 0; z = interval(v, 100); rows.append(dict(pos=i, label=n, left=100 * s, right=100 * (s + v[0]), minus=z["minus"], plus=z["plus"], est=num(100 * v[0], 1, True), ci=span(100 * v[1], 100 * v[2]))); at = s + v[0]
    table(DATA / "ledger.csv", rows); late = X["opponents' trip after the first 7 s"]["per jump shot"]; rows = []
    for i, (n, v) in enumerate([("First 7 seconds", x["price, first 7 s"]), ("After 7 seconds", late), ("Whole possession", x["price"])]):
        rows.append(dict(pos=i, label=n, **interval(v, 100), est=num(100 * v[0], 1, True), ci=span(100 * v[1], 100 * v[2])))
    table(DATA / "ledger-time.csv", rows); return {}


def steps():
    g = R["raw averages"]; rows = []; S = list(R["steps"].values())
    for i, (n, s) in enumerate(zip(["0 to 1", "1 to 2", "2 to 3--4"], S)):
        a, b = interval(s["rebounds"]), interval(s["V"], 100); rows.append(dict(pos=i, label=n, reb=a["x"], rebminus=a["minus"], rebplus=a["plus"], V=b["x"], Vminus=b["minus"], Vplus=b["plus"], rebest=num(s["rebounds"][0], 1, True), Vest=num(100 * s["V"][0], 1, True)))
    table(DATA / "steps.csv", rows); return {"shots %s" % k: f"{g[f'miss {k}']['shots'] + g[f'make {k}']['shots']:,}" for k in range(4)}


def checks():
    c = R["centers and everyone else"]
    G = [[("Primary specification", R["MAIN"])], [("Crashing judged 0.6 s after release", R["early version"]), ("Players moving in from outside 8 ft", R["only players who ran in"])],
         [("Team-by-game fixed effects", R["a separate average for each team in each game"]), ("Player fixed effects, both teams", R["a separate average for each player"])],
         [("Crash zone of 6 ft", R["rule: near 6 feet"]), ("Crash zone of 10 ft", R["rule: near 10 feet"]), ("Approach of 4 ft", R["rule: 4 feet gained"]), ("Approach of 6 ft", R["rule: 6 feet gained"])],
         [("Three-point attempts", R["threes"]), ("Long two-point attempts", R["long twos"]), ("Center crashes", c["a center goes"]), ("Noncenter crashes", c["anyone else goes"])],
         [("Final 24 seconds restored", R["last 24 seconds put back"]), ("Garbage time restored", R["garbage time put back"])], [("Predicted from other games (exploratory)", dict(V=X["habit"]["V, from habits"]))]]
    rows, at = [], 0
    for i, g in enumerate(G):
        for n, v in g:
            rows.append(dict(pos=at, label=n, kind="main" if not i else "later" if i == len(G) - 1 else "plan", **interval(v["V"], 100), est=num(100 * v["V"][0], 1, True), ci=span(100 * v["V"][1], 100 * v["V"][2]))); at += 1
        at += .55
    for k in ("main", "plan", "later"):
        table(DATA / f"checks-{k}.csv", [r for r in rows if r["kind"] == k])
    table(DATA / "checks.csv", rows); return {}


def tables():
    """Rows of the paper's tables. Points are per 100 shots. A dagger marks an interval that includes zero."""
    m = R["MAIN"]; c = R["centers and everyone else"]; S = list(R["steps"].values())
    f = lambda v, k=100, d=1: f"{num(k * v[0], d, True)} & {span(k * v[1], k * v[2], d)}"                                      # noqa: E731
    top = [("Net points per 100 jump shots, $V$", f(m["V"]), "Positive"), ("Offensive rebounds per 100 misses", f(m["misses: rebounds won per 100"], 1), "Positive"), ("Opponent points per 100 makes, $\\beta^C_{\\mathrm{make}}$", f(m["makes: opponent's next trip"]), "No cost detected"), None,
           ("Opponent points per 100 makes, first 7 seconds", f(m["makes: opponent, first 7 s"]), ""),
           ("Second-chance points per 100 misses, $\\beta^R_{\\mathrm{miss}}$", f(m["misses: second-chance points"]), ""), ("Opponent points per 100 misses, $\\beta^C_{\\mathrm{miss}}$", f(m["misses: opponent's next trip"]), ""), ("Net points per 100 misses", f(m["misses: net"]), ""), ("Net points per 100 makes", f(m["makes: net"]), ""), None,
           ("Crashers, makes minus misses", f(m["balance: more who went on makes"], 1, 3), "Balanced")]
    (DATA / "tab-main.tex").write_text("\n".join("\\addlinespace" if r is None else " & ".join(r) + " \\\\" for r in top) + "\n")
    x = json.loads((OUT / "timeouts_price.json").read_text()); TO = {"V": [v / 100 for v in x["1 net value V"]["after"]], "price after makes": [v / 100 for v in x["TO1"]["price, no early timeout"]]}
    A = [("Primary specification", m), ("Crashing judged 0.6 s after release", R["early version"]), ("Team-by-game fixed effects", R["a separate average for each team in each game"]), ("Player fixed effects, both teams", R["a separate average for each player"]), ("Players moving in from outside 8 ft", R["only players who ran in"]), None,
         ("Crash zone of 6 ft", R["rule: near 6 feet"]), ("Crash zone of 10 ft", R["rule: near 10 feet"]), ("Approach of 4 ft", R["rule: 4 feet gained"]), ("Approach of 6 ft", R["rule: 6 feet gained"]), None,
         ("Three-point attempts", R["threes"]), ("Long two-point attempts", R["long twos"]), ("Center crashes", c["a center goes"]), ("Noncenter crashes", c["anyone else goes"]), ("Final 24 seconds restored", R["last 24 seconds put back"]), ("Garbage time restored", R["garbage time put back"]), None,
         ("First crasher", S[0]), ("Second crasher", S[1]), ("Third or fourth crasher", S[2]), ("Players retreating, in place of crashing", R["players who ran back"]), None, ("Early timeouts omitted (exploratory)", TO)]
    out = []
    for r in A:
        if r is None:
            out.append("\\addlinespace"); continue
        n, d = r; reb = d.get("rebounds", d.get("misses: rebounds won per 100")); mk = d.get("price after makes") or d.get("makes: opponent's next trip") or [-d["makes: net"][0], -d["makes: net"][2], -d["makes: net"][1]]
        out.append(f"{n} & {f(d['V'])} & {f(reb, 1) if reb else '-- & '} & {f(mk)} \\\\")
    (DATA / "tab-all.tex").write_text("\n".join(out) + "\n")
    T = json.loads((OUT / "full/transition.json").read_text())["thirds"]; L = json.loads((OUT / "full/legs.json").read_text()); pick = ("V", "price, first 7 s", "price, whole trip"); row = lambda n, d: f"{n} & " + " & ".join(f(d[k]) for k in pick) + " \\\\"      # noqa: E731
    out = ["\\multicolumn{7}{@{}l}{\\textit{Opponent's transition scoring}} \\\\"] + [row("\\quad " + n, T[k]) for n, k in (("Lowest third", "worst third"), ("Middle third", "middle"), ("Highest third", "best third"), ("Highest minus lowest", "best minus worst"))]
    for t, k, a, b in (("Crasher's usual speed", "speed", "Below median", "Above median"), ("Crasher's running in the previous 3 minutes", "load", "Below median", "Above median"), ("Crasher's usual crash frequency", "will", "Below median", "Above median")):
        out += ["\\addlinespace", "\\multicolumn{7}{@{}l}{\\textit{" + t + "}} \\\\", row("\\quad " + a, L[k]["low"]), row("\\quad " + b, L[k]["high"]), row("\\quad Below minus above", L[k]["low minus high"])]
    (DATA / "tab-who.tex").write_text("\n".join(out) + "\n"); return {}


def spots():
    s = X["spots"]; L = {"near": "Within 8 ft", "middle": "8 to 20 ft", "corner": "Corner", "top": "Above the corners"}
    table(DATA / "spots.csv", [dict(pos=i, label=L[k], **interval(s[k]["V"], 100), est=num(100 * s[k]["V"][0], 1, True), ci=span(100 * s[k]["V"][1], 100 * s[k]["V"][2])) for i, k in enumerate(L)])
    v = {}
    for k in L:
        v[f"{k} share"] = f"{100 * s[k]['share who went']:.0f}"; v[f"{k} n"] = f"{s[k]['players standing there']:,}"; v[f"{k} tint"] = round(8 + 70 * s[k]["share who went"])
    return v


if __name__ == "__main__":
    DATA.mkdir(parents=True, exist_ok=True); v = {"q": f"{R['MAIN']['q']:.3f}", "1-q": f"{1 - R['MAIN']['q']:.3f}"}
    for f in (opening, balance, ledger, steps, checks, tables, spots):
        v.update(f())
    values(DATA / "values.tex", v); a = sys.argv[1:]
    if a != ["data"]:
        build(STUDY, a or NAMES)
