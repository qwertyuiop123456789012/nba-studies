"""EXPLORATORY, locked in ../plan-timeouts.md before it was run. The price of one more goer after a made shot when an early timeout didn't come first, and when timeouts happen.

python3 timeouts_price.py --test    shuffled results with a planted price of 20 points per 100, and shuffled timeouts: checks the code without showing anything real
python3 timeouts_price.py           the real thing. Writes ~/nba-reruns/06-crash-cost/timeouts_price.json

Early timeout: before the next play and at most 2 seconds of game clock after the basket. Prices are points per 100 makes. Shares are percent. Every list of three is an
estimate and its 95% interval, the wider of redraws by game and by shooting team, and every version uses the same redraws.
"""
import os
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(v, "1")
import gzip                                     # noqa: E402
import json                                     # noqa: E402
import sys                                      # noqa: E402
from multiprocessing import Pool                # noqa: E402
import numpy as np                              # noqa: E402
import pandas as pd                             # noqa: E402
import crash as K                               # noqa: E402
from timeouts import DEAD, OUT, ROOT, actions, left    # noqa: E402

PLAY = ("made shot", "missed shot", "free throw", "rebound", "turnover"); B = 2000


def kind(x):
    return "timeout" if "timeout" in ((x["actionType"] or "") + (x["description"] or "")).lower() else (x["actionType"] or "").lower()


def first(a, i, stop):
    """The first timeout after event i and before the event that ends the search: seconds after event i, and the event. None if there isn't one."""
    for y in a[i + 1:]:
        k = kind(y)
        if k == "timeout":
            return (left(a[i]) - left(y), y) if y["period"] == a[i]["period"] else None
        if stop(k):
            return None


def one(p):
    r = actions(json.loads(gzip.open(p, "rt").read())); rows = []
    if not r:
        return rows
    a = r[1]                                                  # a timeout's team, or a team rebound's, is in personId
    for i, x in enumerate(a):
        if x["actionType"] == "Made Shot":
            t, w = first(a, i, lambda k: k not in DEAD), first(a, i, lambda k: k in PLAY); who = "none" if t is None else "official" if not t[1]["personId"] else "shooting team" if t[1]["personId"] == x["teamId"] else "other team"
            rows.append((r[0], x["actionNumber"], 1, np.nan if t is None else t[0], np.nan if w is None else w[0], who))
        elif x["actionType"] == "Missed Shot":
            j = next((j for j in range(i + 1, len(a)) if kind(a[j]) in PLAY), None); t = None
            if j is not None and kind(a[j]) == "rebound" and (a[j]["teamId"] or a[j]["personId"]) != x["teamId"]:
                t = first(a, j, lambda k: k not in DEAD)
            rows.append((r[0], x["actionNumber"], 0, np.nan if t is None else t[0], np.nan, "none"))
    return rows


def wide(est, draws):
    iv = [np.nanpercentile(draws[k], [2.5, 97.5]) for k in ("game", "team")]; return [float(est), *map(float, max(iv, key=lambda v: v[1] - v[0]))]


class Price:
    """One slope in every redraw."""
    def __init__(self, r, i=0, j=0, by=100.):
        self.e = by * r["est"][i, j]; self.d = {k: by * r[k][:, i, j] for k in ("game", "team")}

    def mix(self, o, a, b):
        n = Price.__new__(Price); n.e = a * self.e + b * o.e; n.d = {k: a * self.d[k] + b * o.d[k] for k in self.d}; return n

    def show(self):
        return wide(self.e, self.d)


def logit(X, y, w, b=None, steps=25):
    """Ridge logistic regression, C = 1, the first column (the constant) free of the penalty."""
    b = np.zeros(X.shape[1]) if b is None else b.copy(); R = np.ones(X.shape[1]); R[0] = 0
    for _ in range(steps):
        p = 1 / (1 + np.exp(-np.clip(X @ b, -30, 30))); g = X.T @ (w * (p - y)) + R * b; h = (X * (w * p * (1 - p))[:, None]).T @ X; h[np.diag_indices_from(h)] += R + 1e-8; s = np.linalg.solve(h, g); b -= s
        if np.abs(s).max() < 1e-5:
            break
    return b


def weighted(w, b=None):
    """The price with each make that had no early timeout weighted by 1 / (1 - its chance of one), cut at 5. w is how often each row is drawn."""
    k = w > 0; w, X, t, Z = w[k], J["L"][k], J["early"][k], J["Z"][k]; b = logit(X, t, w, b); p = 1 / (1 + np.exp(-np.clip(X @ b, -30, 30))); u = w * ~t * np.minimum(1 / (1 - p), 5); A = (Z * u[:, None]).T @ Z
    return 100 * np.linalg.solve(A + 1e-6 * np.eye(len(A)) * u.sum(), Z.T @ (u * J["y"][k]))[0], b


def piece(a):
    k, lo, hi = a; return [weighted(J["w"][k][i][J["g"][k]], J["b"])[0] for i in range(lo, hi)]


if __name__ == "__main__":
    test = "--test" in sys.argv; d, q, _ = K.study()
    if not test:
        plans = json.loads((K.HERE / "study.json").read_text())["locked_plans"]; assert "plan-timeouts.md" in plans, "lock the plan first"
    with Pool(6) as pool:
        T = pd.DataFrame([x for r in pool.map(one, sorted((ROOT / "data/tracking/raw/camera_match").glob("PlayByPlayV3-*.gz"))) for x in r], columns=["game", "action", "made", "gap", "gap_wide", "who"])
    n0 = len(d); d = d.merge(T, on=["game", "action", "made"], how="left", validate="1:1", indicator=True); assert len(d) == n0 and (d._merge == "both").all()
    make = (d.made == 1).to_numpy(); miss = ~make; gap = d.gap.to_numpy().copy(); early = make & (gap <= 2); late = make & (gap > 2); assert (early.sum(), late.sum(), (make & (gap <= 0)).sum()) == (810, 425, 449)
    rng = np.random.default_rng(7)
    if test:
        for u in (make, miss):
            i = np.flatnonzero(u); s = rng.permutation(i); d.loc[i, ["next", "quick", "second", "net", "oreb"]] = d.loc[s, ["next", "quick", "second", "net", "oreb"]].to_numpy()
        i = np.flatnonzero(make); s = rng.permutation(i); early[i], late[i], gap[i] = early[s], late[s], gap[s]; d["next"] = d.next.astype(float) + .2 * d.n * (make & ~early); d["net"] = d.second.astype(float) - d.next
    C = K.controls(d); F = K.Fit(d, B=B); Y = np.column_stack([d.next, d.quick, d.net]).astype(float); n = d.n.to_numpy(float)
    band = pd.cut(d.sec, [-1, 60, 180, 360, 1000], right=False, labels=["under 1 minute", "1 to 3 minutes", "3 to 6 minutes", "over 6 minutes"]).astype(str); per = d.period.clip(upper=5).astype(str); tb = pd.get_dummies(per + band, drop_first=True).to_numpy(float)
    P = lambda use, j=0, nn=n, c=C: Price(F(use, nn, c, Y), j=j)                                                           # noqa: E731
    every = F(make, n, C, Y); allm = Price(every); clean = F(make & ~early, n, C, Y); new = Price(clean); mi = F(miss, n, C, Y)
    if not test:
        old = json.loads((OUT / "full/crash.json").read_text())["MAIN"]["makes: opponent's next trip"]; assert np.allclose(np.array(old) * 100, allm.show(), atol=1e-6), (old, allm.show())
    diff = lambda x, y=allm: x.mix(y, 1, -1).show()                                                                        # noqa: E731
    c = diff(new); verdict = "no change that matters" if c[1] > -1 and c[2] < 1 else "a change that matters" if c[1] > 1 or c[2] < -1 else "can't tell"
    res = {"TO1": {"makes": int(make.sum()), "left out": int(early.sum()), "price, all makes": allm.show(), "price, no early timeout": new.show(), "change": c, "verdict": verdict}}
    s = early.sum() / make.sum(); res["supposed prices of early-timeout shots"] = {str(p): (lambda z: [v + s * p for v in z])([(1 - s) * v for v in new.show()]) for p in (0, 10, 20, 30)}
    V0, V1 = Price(mi, j=2).mix(Price(every, j=2), q, 1 - q), Price(mi, j=2).mix(Price(clean, j=2), q, 1 - q); qa, qc = Price(every, j=1), Price(clean, j=1)
    res["1 net value V"] = {"before": V0.show(), "after": V1.show(), "change": diff(V1, V0)}; res["2 first 7 seconds"] = {"before": qa.show(), "after": qc.show(), "change": diff(qc, qa)}
    forms = {"3 cut at 4 seconds": gap <= 4, "3 no time off the clock": gap <= 0, "3 all timeouts, early and late": ~np.isnan(gap), "4 searching past fouls, violations and replays": d.gap_wide.to_numpy() <= 2}
    for k, m in forms.items():
        x = P(make & ~m); res[k] = {"left out": int((make & m).sum()), "price": x.show(), "change": diff(x)}
    calm = ~(((d.period == 4) & (d.sec <= 180)) | (d.period > 4)).to_numpy(); x0, x1 = P(make & calm), P(make & calm & ~early); res["5 without the last 3 minutes and overtime"] = {"makes": int((make & calm).sum()), "left out": int((make & calm & early).sum()), "before": x0.show(), "after": x1.show(), "change": diff(x1, x0)}
    em = miss & (d.gap.to_numpy() <= 2); V2 = Price(F(miss & ~em, n, C, Y), j=2).mix(Price(clean, j=2), q, 1 - q); res["6 misses too: V"] = {"misses left out": int(em.sum()), "after": V2.show(), "change": diff(V2, V0)}
    # the mix of situations put right
    L = np.column_stack([C, tb])[make]; L[:, 1:] = (L[:, 1:] - L[:, 1:].mean(0)) / np.maximum(L[:, 1:].std(0), 1e-9); L = L[:, np.r_[True, L[:, 1:].std(0) > 0]]
    J = dict(L=L, early=early[make], y=Y[make, 0], Z=np.column_stack([n, C])[make], w=F.w, g={"game": F.g[make], "team": F.t[make]}); e, b = weighted(np.ones(make.sum())); J["b"] = b
    if test:
        from sklearn.linear_model import LogisticRegression
        m = LogisticRegression(C=1, max_iter=5000, tol=1e-8).fit(L[:, 1:], J["early"]); print("largest gap to scikit-learn's chances", np.abs(m.predict_proba(L[:, 1:])[:, 1] - 1 / (1 + np.exp(-L @ b))).max(), file=sys.stderr)
    jobs = [(k, a, min(a + 50, B)) for k in ("game", "team") for a in range(0, B, 50)]
    import multiprocessing as mp
    with mp.get_context("fork").Pool(6) as pool:
        got = pool.map(piece, jobs)
    W = Price.__new__(Price); W.e = e; W.d = {k: np.array([v for j, g in zip(jobs, got) if j[0] == k for v in g]) for k in ("game", "team")}; pr = 1 / (1 + np.exp(-L @ b)); res["weighted for the mix of situations"] = {"price": W.show(), "change": diff(W), "largest weight": float((1 / (1 - pr)).max())}
    # when timeouts happen
    lead = d.lead.to_numpy(); size = pd.cut(np.abs(lead), [-1, 5, 10, 15, 99], labels=["0 to 5", "6 to 10", "11 to 15", "over 15"]).astype(str); side = np.where(lead > 0, "ahead by ", np.where(lead < 0, "behind by ", "tied")); marg = np.where(lead == 0, "tied", np.char.add(side.astype(str), np.asarray(size, str))); goers = d.n.clip(upper=3).map({0: "0", 1: "1", 2: "2", 3: "3 or 4"})

    def share(m, t):
        out = []
        for k, g in (("game", F.g), ("team", F.t)):
            a, z = (np.bincount(g[x], minlength=F.w[k].shape[1]) for x in (m & t, m)); out.append(100 * (F.w[k] @ a) / np.maximum(F.w[k] @ z, 1))
        return wide(100 * (m & t).sum() / m.sum(), dict(game=out[0], team=out[1]))
    res["when"] = {nm: {lab: {"makes": int((make & (v == lab)).sum()), "early": share(make & (v == lab), early), "late": share(make & (v == lab), late)} for lab in sorted(set(v[make]))} for nm, v in (("goers", goers.to_numpy()), ("margin before the shot, shooting team", marg), ("period", per.to_numpy()), ("time left", band.to_numpy()))}
    res["when"]["all"] = {"early": share(make, early), "late": share(make, late)}; yy = 100. * np.column_stack([early, late]); g = F(make, n, np.column_stack([C, tb]), yy); res["goers and timeouts, per goer"] = {"early": Price(g, j=0, by=1).show(), "late": Price(g, j=1, by=1).show()}
    res["charged to"] = {k: d.who[m].value_counts().to_dict() for k, m in (("early", make & (d.gap <= 2)), ("late", make & (d.gap > 2)))}
    print(json.dumps(res, indent=1)); (OUT / ("timeouts_test.json" if test else "timeouts_price.json")).write_text(json.dumps(res, indent=1))
