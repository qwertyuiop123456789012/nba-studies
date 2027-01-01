"""Does RV2 say "the two skills go together" when they don't? MADE-UP NUMBERS ONLY. No real game is opened.

Teams really play each other here. A team never plays itself, so a good defensive rebounding team pulls
down every OREB% except its own. That alone tilts the graph of raw percentages upwards.
  raw       plan versions 1 to 3: raw DREB% on raw OREB%
  adjusted  first work out all 30 teams' offense and defense together (least squares,
            every pair of teams weighted by the misses between them), then fit one on the other
  halves    plan version 4: the same, but each half of the season is adjusted on its own, and OREB% in one half
            stands in for OREB% in the other, as in step 2. This stops luck in OREB% from shrinking the slope
For each: the average slope, and how often the plan's rule says the two go together.

Run: python3 link_check.py [number of made-up leagues per case]
"""
import os
import sys
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ[_v] = "1"
import numpy as np
from multiprocessing import Pool

T, Y, MISSES, B = 30, 17, 46, 400
SD_O, SD_D, STAY = 2.19, 1.39, .3          # true spreads with luck removed, and the part that belongs to the franchise


def schedule(rng):
    g = np.full((T, T), 2) - 2 * np.eye(T, dtype=int)
    for _ in range(24):
        q = rng.permutation(T); g[q[:15], q[15:]] += 1; g[q[15:], q[:15]] += 1
    return g


def adjust(X, n):
    """Offense and defense of all teams at once: rate = league + offense of one - defense of the other."""
    league = X.sum() / n.sum(); E = X - n * league
    A = np.block([[np.diag(n.sum(1)), -n], [-n.T, np.diag(n.sum(0))]]).astype(float)
    s = np.linalg.lstsq(A, np.r_[E.sum(1), -E.sum(0)], rcond=None)[0] * 100
    return s[:T], s[T:]


def interval(o, d, z, rng):
    """The plan's rule: redraw franchises, redraw seasons, the wider 95% interval decides.
    Slope of d on o with z standing in for o (z is o itself for a plain fit). Shapes: way round, team, season."""
    def cov(w, a, b):
        w = w[:, None, :, None]
        return (w * a * b).sum(2) / T - (w * a).sum(2) / T * (w * b).sum(2) / T          # draws, ways, seasons
    def by_team(w):                                       # average over seasons and ways, then divide: steadier than
        return cov(w, z, d).mean((1, 2)) / cov(w, z, o).mean((1, 2))                   # averaging noisy ratios
    one = np.ones((1, T)); cd, co = cov(one, z, d)[0].mean(0), cov(one, z, o)[0].mean(0)
    w = rng.multinomial(Y, np.ones(Y) / Y, size=B)
    a = np.percentile(by_team(rng.multinomial(T, np.ones(T) / T, size=B).astype(float)), [2.5, 97.5])
    b = np.percentile((w @ cd) / (w @ co), [2.5, 97.5])
    return cd.sum() / co.sum(), a if a[1] - a[0] >= b[1] - b[0] else b


def one(args):
    link, seed = args; rng = np.random.default_rng(seed)
    trait = lambda: np.sqrt(STAY) * rng.normal(size=(T, 1)) + np.sqrt(1 - STAY) * rng.normal(size=(T, Y))
    o = SD_O * trait(); r = link * SD_O / SD_D; d = link * o + SD_D * np.sqrt(1 - r * r) * trait()
    raw, adj, half = np.empty((2, T, Y)), np.empty((2, T, Y)), np.empty((2, 2, T, Y))
    for y in range(Y):
        g = schedule(rng); up = np.triu(rng.binomial(g, .5)); g1 = up + up.T
        p = np.clip((28 + o[:, y][:, None] - d[:, y][None]) / 100, .02, .9)
        N = [g1 * MISSES, (g - g1) * MISSES]; XX = [rng.binomial(m, p) for m in N]
        for h in (0, 1):
            half[h, :, :, y] = adjust(XX[h], N[h])
        n, X = N[0] + N[1], XX[0] + XX[1]
        raw[:, :, y] = 100 * X.sum(1) / n.sum(1), 100 - 100 * X.sum(0) / n.sum(0)
        adj[:, :, y] = adjust(X, n)
    out = []
    for a, b, z in ((raw[:1], raw[1:], raw[:1]), (adj[:1], adj[1:], adj[:1]), (half[:, 0], half[:, 1], half[::-1, 0])):
        m, iv = interval(a, b, z, rng); out += [m, iv[0] > 0, iv[0] <= link <= iv[1]]
    return out


def main(n):
    tilt = (SD_O ** 2 + SD_D ** 2) / (T - 1) / SD_O ** 2
    print(f"{n} made-up leagues per case, {Y} seasons each. Tilt expected from the schedule alone: {tilt:+.3f}\n")
    with Pool(6) as pool:
        for link in (0., .1, .15, .2):
            r = np.array(pool.map(one, [(link, 90000 + int(link * 1e6) + i) for i in range(n)], chunksize=10))
            se = r.std(0) / np.sqrt(n)
            print(f"true slope {link:.2f}\n   " + "\n   ".join(
                f"{k}: average slope {r[:, j].mean():+.3f} (give or take {2 * se[j]:.3f}), says they go together {r[:, j + 1].mean():.0%}, interval holds the truth {r[:, j + 2].mean():.0%}"
                for j, k in ((0, "raw"), (3, "adjusted"), (6, "halves"))), flush=True)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 600)
