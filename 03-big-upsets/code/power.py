"""Study 03: what could each test find, given the real counts? Outcomes are MADE UP, and no result of a massive underdog is read.
Run: python power.py <data folder> <count.py's output folder> q1|q2
As the plan says, the usual size of a miss against the line comes from real games with spreads below 12, and only from those."""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd
import count as c, plan_sims as ps

def q1_study(arg):                       # plan_sims.q1 with the real number of games at each spread
    seed, kind, gap, n, B = arg; S, K, BIG = ps.S, ps.K, ps.BIG; g = np.random.default_rng(seed); width = 12.4
    p = ps.norm.cdf(S / width) if kind == 'bell' else 1 / (1 + np.exp(-1.72 * S / width)); w = g.binomial(n, np.clip(np.where(BIG, p - gap, p), 0, 1))
    q = np.concatenate([w, n - w], 1); d = np.stack([g.multinomial(int(q[y].sum()), q[y] / q[y].sum(), B) for y in range(ps.Y)], 1); rw, rn = d[..., :K], d[..., :K] + d[..., K:]
    T = ps.Y - ps.FIRST; pick = g.integers(0, T, (B, T)); sign = []
    for k in ('logistic', 'bell'):
        a, m = ps.gaps(rn, rw, rn, rw, k); one = 100 * a.sum(1) / m.sum(1); a, m = ps.gaps(rn, rw, n[None], w[None], k); two = 100 * np.take_along_axis(a, pick, 1).sum(1) / np.take_along_axis(m, pick, 1).sum(1)
        lo, hi = max((np.percentile(x, (2.5, 97.5)) for x in (one, two)), key=lambda v: v[1] - v[0]); sign.append(1 if lo > 0 else -1 if hi < 0 else 0)
    return sign[0] == sign[1] != 0

def cross(z): z = z - z.mean(-2, keepdims=True); return np.einsum('...ni,...nj->...ij', z, z)
def slope(C): return np.linalg.solve(C[..., :-1, :-1], C[..., :-1, -1:])[..., 0, 0]

def q2_study(arg):                       # the real games, groups, spreads and absences, with made-up surprises
    seed, plant, gap, Q, good, bad, miss, B = arg; g = np.random.default_rng(seed); m = Q.missing.to_numpy(); rating = Q.rating.to_numpy() + g.normal(0, 2, len(Q))
    e = {'nothing': 0 * m, 'every short-handed team': m, 'only the better ones': m * (rating > np.median(Q.rating))}[plant]
    if gap: e = e * gap / (e[good].mean() - e[bad].mean())
    y = e + g.normal(0, 1, len(Q)) * Q.season.map(miss).to_numpy(); X = np.column_stack([good, Q['size'], Q.home, Q.fav_missing, y]).astype(float); Z = [X[(good | bad) & (Q.season == s).to_numpy()] for s in sorted(Q.season.unique())]
    C = np.array([cross(z) for z in Z]); k = len(Z); seasons = slope(np.einsum('by,yij->bij', g.multinomial(k, np.ones(k) / k, B), C)); games = slope(sum(cross(z[g.integers(0, len(z), (B, len(z)))]) for z in Z))
    lo, hi = max((np.percentile(x, (2.5, 97.5)) for x in (seasons, games)), key=lambda v: v[1] - v[0]); return slope(C.sum(0)), lo > 0, hi < 0

if __name__ == '__main__':
    folder, out = (Path(a).expanduser() for a in sys.argv[1:3]); N, B = 300, 200
    with ProcessPoolExecutor(3) as ex: A = pd.concat(ex.map(c.games, [folder] * 14, c.SEASONS))
    A = A[A.why == 'used']
    if sys.argv[3] == 'q1':
        n = np.array([np.bincount(np.clip(np.floor(A.spread[(A.season == y) & (A.spread != 0)].abs() * 2).astype(int) - 1, 0, ps.K - 1), minlength=ps.K) for y in c.SEASONS])
        print('test games at 12 or more:', n[ps.FIRST:, ps.BIG].sum()); J = [('bell', .04), ('logistic', .04), ('bell', -.04), ('logistic', -.04), ('bell', .05), ('logistic', 0)]
        with ProcessPoolExecutor(4) as ex: R = np.array(list(ex.map(q1_study, [(i, k, d, n, B) for k, d in J for i in range(N)], chunksize=10)), float)
        for i, (k, d) in enumerate(J): print(f'Q1, {k} curve true, gap {100*d:+.0f}: U1 holds {100*R[i*N:(i+1)*N].mean():.0f}%')
    else:
        small = A[A.spread.abs() < c.BIG]; miss = (small.margin - small.spread).groupby(small.season).std(); Q = pd.read_parquet(out / 'q2_groups.parquet').reset_index(drop=True)
        print('usual miss on spreads below 12: %.1f points over all seasons, %.1f to %.1f by season' % ((small.margin - small.spread).std(), miss.min(), miss.max()))
        r, m = Q.rating.to_numpy(), Q.missing.to_numpy(); mid, hi = np.median(r), np.median(m); print('missing share, lowest tenth to highest tenth:', [f'{100*v:.0f}%' for v in np.quantile(m, (.1, .25, .5, .75, .9))])
        cuts = {'the plan: whole is up to 25%': hi} | {f'whole is up to {v}%': v / 100 for v in (15, 10, 5)}; J = []
        for name, v in cuts.items():
            good, bad = (r > mid) & (m > hi), (r <= mid) & (m <= v); print(f'{name}: groups of {good.sum()} and {bad.sum()}, missing {100*m[good].mean():.0f}% and {100*m[bad].mean():.0f}% on average')
            J += [(name, p, d, good, bad) for p, d in ((('nothing', 0),) if v == hi else ()) + (('every short-handed team', 3), ('only the better ones', 3))]
        M = [1200 if j[0].startswith('the plan') else N for j in J]; at = np.cumsum([0] + M)                 # more studies for the rows that decide
        with ProcessPoolExecutor(3) as ex: R = np.array(list(ex.map(q2_study, [(i, p, d, Q, good, bad, miss, B) for (_, p, d, good, bad), k in zip(J, M) for i in range(k)], chunksize=10)), float)
        for i, (name, p, d, *_) in enumerate(J): x = R[at[i]:at[i+1]]; print(f'Q2, {name} | planted: {p}, gap {d} | measured {x[:, 0].mean():+.1f}, standard error {x[:, 0].std():.2f} | U2 holds {100*x[:, 1].mean():.0f}%, opposite {100*x[:, 2].mean():.0f}%')
