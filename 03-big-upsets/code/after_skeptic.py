"""Study 03, EXPLORATORY: tests added after the skeptic attacked the result on 2026-12-29. None was planned.
Run: python after_skeptic.py <out>      (count.py's and analyse.py's output folder)"""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
from scipy.stats import chi2, norm
import analyse as a, count as c

def chance(X, b, kind): e = np.einsum('kj,bj->bk', X, b); return e, np.clip(norm.cdf(e) if kind == 'bell' else 1 / (1 + np.exp(-e)), 1e-9, 1 - 1e-9)

def fit(X, n, w, kind):
    """Curves with one or more terms, fitted to wins. n and w: one row per redraw, one column per spread."""
    b = np.zeros((len(n), X.shape[1])); b[:, 0] = .08 if kind == 'bell' else .14
    for _ in range(12):
        e, p = chance(X, b, kind); f = norm.pdf(e) if kind == 'bell' else p * (1 - p); v = p * (1 - p)
        b = b + np.linalg.solve(np.einsum('bk,ki,kj->bij', n * f * f / v, X, X), np.einsum('bk,ki->bi', f * (w - n * p) / v, X)[..., None])[..., 0]
    return b

def bend(G, W, rng, kind, terms, lo=c.BIG, hi=99):
    """The plan's test at spreads from lo up to hi (12 or more unless said), with a curve of 1 term (as planned) or 2 (spread and spread squared). Fitted below 12 on the last five seasons."""
    s, y = G.spread.abs().to_numpy(float), G.season.to_numpy(); won = ((G.margin > 0) == (G.spread > 0)).to_numpy(); small = (s < c.BIG) & (s > 0); cells, k = np.unique(s[small], return_inverse=True); X = lambda v: np.column_stack([v ** (j + 1) for j in range(terms)])
    hot = np.zeros((len(G), len(cells))); hot[np.flatnonzero(small), k] = 1; W = np.vstack([np.ones(len(G)), W]).astype(float); F = {v: (W[:, y == v] @ hot[y == v], W[:, y == v] @ (hot * won[:, None])[y == v]) for v in c.SEASONS}
    kept, redrawn, N, up, Wn = [], [], [], [], []
    for v in range(2016, 2027):
        back = range(max(2013, v - 5), v); b = fit(X(cells), sum(F[z][0] for z in back), sum(F[z][1] for z in back), kind); i = (y == v) & (s >= lo) & (s < hi); d = (~won[i]) - (1 - chance(X(s[i]), b, kind)[1]); kept.append(d.sum(1)); redrawn.append((d * W[:, i]).sum(1)); N.append(i.sum()); Wn.append(W[:, i].sum(1))
    kept, redrawn, N, Wn = np.array(kept).T, np.array(redrawn).T, np.array(N), np.array(Wn).T; pick = rng.integers(0, len(N), (len(W) - 1, len(N)))
    n, w = F[2013][0][:1] * 0, F[2013][1][:1] * 0
    for v in c.SEASONS: n, w = n + F[v][0][:1], w + F[v][1][:1]
    p = chance(X(cells), fit(X(cells), n, w, kind), kind)[1]; fitness = float((w * np.log(p) + (n - w) * np.log(1 - p)).sum())
    return {'gap': float(100 * kept[0].sum() / N.sum()), **a.wider(100 * redrawn[1:].sum(1) / Wn[1:].sum(1), 100 * np.take_along_axis(kept[1:], pick, 1).sum(1) / N[pick].sum(1))}, fitness

if __name__ == '__main__':
    out = Path(sys.argv[1]).expanduser(); rng = np.random.default_rng(a.SEED + 1); A = pd.read_parquet(out / 'games.parquet'); G = A[A.why == 'used'].reset_index(drop=True); W = a.draws(G, rng); s = G.spread.abs(); R = {}
    for lo, hi in ((.5, 3), (3, 5), (5, 7), (7, 9), (9, 12)): r = a.q1(G, W, rng, (s >= lo) & (s < hi)); R[f'planned curves, spreads {lo} up to {hi}'] = {k: r[k] for k in ('games', 'logistic', 'bell')}
    r = a.q1(G, W, rng, (s >= 12) & (G.season <= 2023)); R['question 1 without the last three seasons'] = {k: r[k] for k in ('games', 'logistic', 'bell')}
    for kind in ('logistic', 'bell'): (one, f1), (two, f2) = (bend(G, W, rng, kind, t) for t in (1, 2)); R[f'{kind}, as planned'] = one; R[f'{kind}, one more bend'] = {**two, 'extra bend below 12, p': float(chi2.sf(2 * (f2 - f1), 1))}
    U = a.results(c.underdogs(G), G); T = U[U.season >= 2016]
    for name, u in (('question 1 seasons', T), ('all 14 seasons', U)): v = u[u.surprise != 0]; R[f'against the spread, {name}'] = {'average': a.average(u.surprise, u.season, rng), 'middle': float(u.surprise.median()), 'beat it': a.average(100 * (v.surprise > 0), v.season, rng)}
    m = [a.average(T.surprise, T.season, np.random.default_rng(k))['high'] for k in range(15)]; R['top end of the average, 15 other sets of redraws'] = [min(m), max(m)]
    Q = c.groups(U)[0]; R['worse and short-handed against the other three groups'] = a.effect(Q, Q.group == 'worse and short-handed', rng)
    Z = G[G.season >= 2016]; night = (Z.when - pd.Timedelta(hours=10)).dt.date; upset = ((Z.margin > 0) != (Z.spread > 0)) & (Z.spread != 0); size = Z.spread.abs(); nights = int(night.groupby(Z.season).nunique().sum())
    R['how often, 2015-16 on'] = {'game nights': nights} | {f'underdogs of {k} or more': {'games': int((size >= k).sum()), 'wins': int((upset & (size >= k)).sum()), 'game nights for each win': round(nights / int((upset & (size >= k)).sum()), 1)} for k in (.5, 7, 10, 12, 15)}
    y = Z.season == 2026; R['how often, 2025-26'] = {'game nights': int(night[y].nunique()), 'wins by underdogs of 12 or more': int((upset & y & (size >= 12)).sum())}
    g2 = np.random.default_rng(a.SEED + 2)
    for lo, hi in ((.5, 3), (3, 5), (5, 7), (7, 9), (9, 12), (12, 15), (15, 99)): R[f'for the paper: logistic, one more bend, spreads {lo} up to {hi}'] = bend(G, W, g2, 'logistic', 2, lo, hi)[0]
    h, l = c.costs([A[A.season == y] for y in range(2013, 2026)]); R['for the paper: home court and L, fitted on 2012-13 to 2024-25'] = [float(h), float(l)]
    (out / 'after_skeptic.json').write_text(json.dumps(R, indent=1)); short = lambda r: f"{r.get('gap', r.get('average', r.get('effect'))):+.2f} ({r['low']:+.2f} to {r['high']:+.2f}, by {r['by']})"
    for k, r in R.items():
        if isinstance(r, list): print(k, np.round(r, 3))
        elif 'low' in r: print(k, short(r), {x: round(v, 4) for x, v in r.items() if x.startswith('extra')} or '')
        else: print(k, {x: (short(v) if isinstance(v, dict) and 'low' in v else v) for x, v in r.items()})
