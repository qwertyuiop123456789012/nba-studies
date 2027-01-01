"""Study 03: do the plan's two rules work? MADE-UP GAMES ONLY. No game data is opened.
How often would each test find an effect that is there, or one that isn't? About two minutes on 7 cores.
Run: python plan_sims.py, or add q1 or q2 for one half. Needs numpy and scipy.
Simpler than the plan in two ways: 200 redraws in place of 2,000, and the full-strength rating is not built.
Q2 takes a team's true rating and adds a random error (1.8 points, unless a row says otherwise)."""
import numpy as np
import sys
from concurrent.futures import ProcessPoolExecutor
from scipy.stats import norm

# ---------- Q1: do underdogs of 12+ win as often as smaller spreads predict? ----------
S = np.arange(.5, 30.5, .5); K = len(S); BIG = S >= 12
Y, FIRST, WINDOW = 14, 3, 5          # 14 seasons, tests start in the 4th, curves use the last 5 seasons

def curve(b, kind): return norm.cdf(b * S) if kind == 'bell' else 1 / (1 + np.exp(-b * S))

def fit(n, w, kind):                 # one number, fitted to wins, on spreads below 12 only
    s = S[~BIG]; n, w = n[..., ~BIG], w[..., ~BIG]; b = np.full(n.shape[:-1] + (1,), .08 if kind == 'bell' else .14)
    for _ in range(4):
        e = b * s
        if kind == 'bell': p = np.clip(norm.cdf(e), 1e-9, 1 - 1e-9); f = norm.pdf(e)
        else: p = 1 / (1 + np.exp(-e)); f = p * (1 - p)
        v = p * (1 - p); b = b + (s * f * (w - n * p) / v).sum(-1, keepdims=True) / (n * (s * f) ** 2 / v).sum(-1, keepdims=True)
    return b

def gaps(nf, wf, nt, wt, kind):      # upsets minus expected, and games, for each test season
    cn, cw = np.cumsum(nf, -2), np.cumsum(wf, -2); a, m = [], []
    for y in range(FIRST, Y):
        z = y - 1 - WINDOW; back = lambda c: c[..., y-1, :] - (c[..., z, :] if z >= 0 else 0)
        p = curve(fit(back(cn), back(cw), kind), kind)[..., BIG]; N, W = nt[..., y, BIG], wt[..., y, BIG]
        x = (N - W - N * (1 - p)).sum(-1); a.append(x); m.append(np.broadcast_to(N.sum(-1), x.shape))
    return np.stack(a, -1), np.stack(m, -1)

def q1(arg):
    seed, kind, gap, drift, B = arg; g = np.random.default_rng(seed); n = []
    for _ in range(Y): r = np.round(np.abs(g.normal(2.3, 6.5, 1230)) * 2) / 2; n.append(np.bincount(np.clip((r[r > 0] * 2 - 1).astype(int), 0, K - 1), minlength=K))
    n = np.array(n); width = np.linspace(12.4 + drift, 12.4 - drift, Y)[:, None]
    p = norm.cdf(S / width) if kind == 'bell' else 1 / (1 + np.exp(-1.72 * S / width)); w = g.binomial(n, np.clip(np.where(BIG, p - gap, p), 0, 1))
    c = np.concatenate([w, n - w], 1); d = np.stack([g.multinomial(int(c[y].sum()), c[y] / c[y].sum(), B) for y in range(Y)], 1); rw, rn = d[..., :K], d[..., :K] + d[..., K:]
    T = Y - FIRST; pick = g.integers(0, T, (B, T)); est, sign = [], []
    for k in ('logistic', 'bell'):
        a, m = gaps(n[None], w[None], n[None], w[None], k); est.append(100 * a.sum() / m.sum())
        a, m = gaps(rn, rw, rn, rw, k); games = 100 * a.sum(1) / m.sum(1)                       # games redrawn
        a, m = gaps(rn, rw, n[None], w[None], k); seasons = 100 * np.take_along_axis(a, pick, 1).sum(1) / np.take_along_axis(m, pick, 1).sum(1)   # test seasons redrawn, their games kept
        lo, hi = max((np.percentile(x, (2.5, 97.5)) for x in (games, seasons)), key=lambda v: v[1] - v[0]); sign.append(1 if lo > 0 else -1 if hi < 0 else 0)
    return est[0], est[1], sign[0] == sign[1] != 0, n[FIRST:, BIG].sum()

# ---------- Q2: better teams that are short-handed, against worse teams that are whole ----------
def q2_season(g, plant, size, late, error, n=1230):
    r = np.clip(g.normal(0, 4.5, 30), -10, 10); a = g.integers(0, 30, n); b = (a + g.integers(1, 30, n)) % 30; miss = np.clip(g.gamma(1.2, .09, (2, n)), 0, .6)
    if late: miss = np.clip(miss + (np.arange(n) / n > .8) * (np.stack([r[a], r[b]]) < -3) * g.uniform(0, .35, (2, n)), 0, .7)   # bad teams sit players late
    loss = lambda q, m: m * (12 + .8 * q); home = g.choice([1, -1], n)
    line = r[a] - loss(r[a], miss[0]) - r[b] + loss(r[b], miss[1]) + 2.5 * home + g.normal(0, 1.2, n); seen = np.stack([r[a], r[b]]) + g.normal(0, error, (2, n)); out = []
    for s, me in ((1, 0), (-1, 1)):
        k = np.round(s * line * 2) / 2 <= -12; m = miss[me][k] * 10; true = (r[a] if me == 0 else r[b])[k]
        # size is points per 10 percentage points missing, except in 'better teams', where it is points and missing players don't matter
        e = size * {'nothing': 0 * m, 'all short-handed': m, 'only better short-handed': m * (true > -2), 'only worse short-handed': m * (true < -5), 'better teams': 1. * (true > -5.9)}[plant]
        out.append(np.column_stack([e + g.normal(0, 12.8, k.sum()), m, seen[me][k], -s * line[k], (s * home[k] + 1) / 2, miss[1 - me][k] * 10]))
    return np.vstack(out)

def q2(arg):
    seed, plant, size, late, error, B = arg; g = np.random.default_rng(seed); D = [q2_season(g, plant, size, late, error) for _ in range(13)]; A = np.vstack(D)
    mm, mr = np.median(A[:, 1]), np.median(A[:, 2]); Z = []
    for d in D:
        good, bad = (d[:, 1] > mm) & (d[:, 2] > mr), (d[:, 1] <= mm) & (d[:, 2] <= mr); k = good | bad; Z.append(np.column_stack([good[k], d[k][:, 3:], d[k][:, 0]]).astype(float))
    def cross(z): z = z - z.mean(-2, keepdims=True); return np.einsum('...ni,...nj->...ij', z, z)       # season constants removed
    def slope(C): return np.linalg.solve(C[..., :-1, :-1], C[..., :-1, -1:])[..., 0, 0]
    C = np.array([cross(z) for z in Z]); est = slope(C.sum(0)); seasons = slope(np.einsum('by,yij->bij', g.multinomial(13, np.ones(13) / 13, B), C)); tot = 0
    for z in Z: tot = tot + cross(z[g.integers(0, len(z), (B, len(z)))])
    lo, hi = max((np.percentile(x, (2.5, 97.5)) for x in (seasons, slope(tot))), key=lambda v: v[1] - v[0])
    good, bad = (A[:, 1] > mm) & (A[:, 2] > mr), (A[:, 1] <= mm) & (A[:, 2] <= mr)
    return est, lo > 0, hi < 0, len(A), good.sum(), bad.sum(), 10 * mm, 10 * A[good, 1].mean(), 10 * A[bad, 1].mean()

if __name__ == '__main__':
    N1, N2, B = 300, 400, 200; want = sys.argv[1:] or ['q1', 'q2']
    J1 = [('bell', 0, 0), ('logistic', 0, 0), ('bell', 0, .4), ('bell', 0, -.4), ('logistic', 0, -.4), ('bell', .04, 0), ('logistic', .04, 0), ('bell', -.04, 0), ('logistic', -.04, 0), ('bell', .05, 0)]
    J2 = [('nothing', 0, 1, 1.8), ('all short-handed', 1.5, 0, 1.8), ('all short-handed', 1.5, 0, 2.5), ('only better short-handed', 3, 0, 1.8), ('only better short-handed', 3.7, 0, 1.8), ('better teams', 3, 0, 1.8),
          ('only worse short-handed', 2, 1, 1.8), ('only worse short-handed', 2, 1, 2.5), ('only worse short-handed', 2, 1, 3.0)]
    with ProcessPoolExecutor(4 if len(want) == 1 else 7) as ex:
        if 'q1' in want:
            R1 = np.array(list(ex.map(q1, [(i,) + j + (B,) for j in J1 for i in range(N1)], chunksize=10)), float)
            print('Q1: true curve, true gap in points, drift | gap measured by the logistic and bell curves | U1 holds')
            for i, (k, gap, dr) in enumerate(J1): x = R1[i*N1:(i+1)*N1].mean(0); print(f'{k:8s} {100*gap:+.0f} {dr:+.1f} | {x[0]:+.1f} {x[1]:+.1f} | {100*x[2]:3.0f}%   ({x[3]:.0f} test games)')
        if 'q2' in want:
            R2 = np.array(list(ex.map(q2, [(i,) + j + (B,) for j in J2 for i in range(N2)], chunksize=10)), float)
            print('Q2: who beats the line, size, rating error | gap measured between the groups | U2 holds, opposite')
            for i, (p, e, l, err) in enumerate(J2):
                z = R2[i*N2:(i+1)*N2]; x = z.mean(0)
                print(f'{p:25s} {e} {err} | {x[0]:+.2f} (standard error {z[:, 0].std():.2f}) | {100*x[1]:3.0f}% {100*x[2]:3.0f}%   ({x[3]:.0f} games, groups of {x[4]:.0f} and {x[5]:.0f}, missing {x[7]:.0f}% and {x[8]:.0f}%, middle {x[6]:.0f}%)')
