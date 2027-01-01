"""Study 03: does count.py do what the plan says? MADE-UP players and margins. Run: python test_count.py <data folder>"""
import sys
from pathlib import Path
import numpy as np, pandas as pd
import count as c

def rotation():
    """Two teams, 40 games. Each player tests one rule."""
    n = 40; G = pd.DataFrame({'game_id': range(n), 'home_id': 1, 'away_id': 2}); box = {}
    for g in range(n):
        a = {10: 30., 11: 20.}                                  # always play
        a[12] = 20. if g < 30 else 'coach'                      # healthy, benched from game 30: never missing
        a[13] = 20. if g < 30 else 'out'                        # hurt from game 30: missing
        if g < 30: a[14] = 20.                                  # not listed from game 30: missing
        if g < 8: a[15] = 20.                                   # released after 8 games: missing, then forgotten after 20
        if g < 30: a[16] = 20.                                  # traded: plays for team 2 from game 31
        if g < 4: a[17] = 30.                                   # only 4 games: never in the rotation
        a[18] = 9. if g < 30 else 'out'                         # under 10 minutes: never in the rotation
        b = {20: 30.};  b.update({16: 20.} if g >= 31 else {}); box[g, 1], box[g, 2] = a, b
    R, _ = c.missing(G, box); s = R.home_share.to_numpy(); close = lambda g, v: abs(s[g] - v) < 1e-9
    checks = {'nobody missing at game 7': close(7, 0), 'released player missing at game 10': close(10, 20 / 150), 'still missing at game 27': close(27, 20 / 150), 'forgotten at game 28': close(28, 0),
              'at 30 the hurt, the unlisted and the traded are out, the benched is not': close(30, 60 / 130), 'traded player gone from the rotation at 33': close(33, 40 / 110), 'no rotation in the first games': np.isnan(s[3])}
    # nothing from tonight or later may change tonight's number
    box2 = {k: (v if k[0] < 25 else {p: 'out' for p in v}) for k, v in box.items()}; checks['later games change nothing earlier'] = np.array_equal(c.missing(G, box2)[0].home_share[:25], s[:25], equal_nan=True)
    return checks

def rating(folder):
    """Real schedules and real absences, made-up strengths and margins. How far off are the ratings?"""
    A, _ = c.build(folder); g = np.random.default_rng(5); S = []; truth = []; H, L = 2.5, 18.
    for y, G in A.groupby('season'):
        G = G.reset_index(drop=True); r = np.clip(g.normal(0, 4.5, 31), -10, 10); T, X = c.design(G); G['margin'] = T @ r + X @ np.array([H, L]) + g.normal(0, 12.8, len(G)); S.append(G); truth.append(r)
    cost = [c.costs(S[:i]) for i in range(1, len(S))]; err = []
    for i in range(1, len(S)):
        R = c.ratings(S[i], cost[i-1]); r = truth[i]
        for s in ('home', 'away'): k = R[f'{s}_before'] >= 10; err.append(np.column_stack([R[f'{s}_rating'][k] - r[R[f'{s}_id'][k]], R[f'{s}_before'][k], r[R[f'{s}_id'][k]]]))
        if i == 5:                                              # leak check: change every margin from the middle of the season on
            half = R.when.iloc[len(R) // 2]; Z = S[i].copy(); Z.loc[Z.when >= half, 'margin'] = 99; same = c.ratings(Z, cost[i-1]); k = (R.when < half); leak = np.allclose(same.home_rating[k], R.home_rating[k])
    e = np.vstack(err); rms = lambda v: float(np.sqrt((v ** 2).mean())); last = cost[-1]
    print(f'planted home court {H} and L {L}: found {last[0]:.2f} and {last[1]:.1f} from 13 seasons, {cost[0][0]:.2f} and {cost[0][1]:.1f} from one')
    print('usual rating error:', {f'{a} to {b} games': round(rms(e[(e[:, 1] >= a) & (e[:, 1] < b), 0]), 1) for a, b in ((10, 20), (20, 40), (40, 60), (60, 83))}, '| all', round(rms(e[:, 0]), 1), '| teams worse than -4:', round(rms(e[e[:, 2] < -4, 0]), 1), 'on average', round(float(e[e[:, 2] < -4, 0].mean()), 1))
    return {'home court is found': abs(last[0] - H) < .4, 'L is found': abs(last[1] - L) < 2.5, 'later margins change no earlier rating': bool(leak)}

if __name__ == '__main__':
    bad = 0
    for k, v in {**rotation(), **rating(Path(sys.argv[1]).expanduser())}.items(): print('pass' if v else 'FAIL', '|', k); bad += not v
    print('all passed' if not bad else f'{bad} FAILED'); sys.exit(bad > 0)
