"""Second build: python build.py fake | count | real"""
import sys, json
import numpy as np, pandas as pd
from scipy.special import expit
from scipy.stats import norm
HERE = '/Users/lucasdee/nba-second-builds/03-big-upsets/'
D = HERE + 'data/'
SEASONS = list(range(2013, 2027))
DRAWS = 2000
SEED = 20261229

# ---------- loading ----------
def load():
    G, B, drops = [], [], []
    for y in SEASONS:
        s = pd.read_parquet(D + f'sched_{y}.parquet')
        s = s[(s.season_type == 2) & (s.type_abbreviation == 'STD')]
        n = pd.concat([s.home_id, s.away_id]).value_counts()
        clubs = set(n[n > 20].index)
        assert len(clubs) == 30
        p = pd.read_parquet(D + f'pbp_{y}.parquet', columns=['game_id', 'home_team_spread', 'home_score', 'away_score',
                            'period_number', 'order_index', 'home_team_id', 'qtr', 'start_game_seconds_remaining'])
        p = p.sort_values(['game_id', 'order_index'], kind='stable')
        a = p.groupby('game_id').agg(spread=('home_team_spread', 'first'), ph=('home_score', 'max'), pa=('away_score', 'max'),
                                     lh=('home_score', 'last'), la=('away_score', 'last'),
                                     per=('period_number', 'max'), phome=('home_team_id', 'first')).reset_index()
        g = s.merge(a, on='game_id', how='left')
        club = g.home_id.isin(clubs) & g.away_id.isin(clubs)
        why = np.select([~g.status_type_completed.astype(bool), ~club, g.per.isna(), g.per < 4, g.spread.isna(),
                         (g.ph != g.home_score) | (g.pa != g.away_score)],
                        ['not completed', 'not two clubs', 'no play-by-play', 'fewer than four periods', 'no spread', 'score disagrees'], 'used')
        assert (g.phome[g.per.notna()] == g.home_id[g.per.notna()]).all()
        lastbad = ((g.lh != g.home_score) | (g.la != g.away_score)) & (why == 'used')
        drops.append(pd.Series(why).value_counts().rename(y))
        drops[-1]['(last row of play-by-play differs, kept)'] = lastbad.sum()
        date = pd.to_datetime(g.game_date)
        t = pd.DataFrame(dict(game_id=g.game_id, season=y, date=date, home=g.home_id, away=g.away_id,
             margin=(g.home_score - g.away_score).astype(float), spread=g.spread, used=why == 'used',
             neutral=g.neutral_site.astype(bool) | ((date >= '2020-07-01') & (date < '2020-11-01'))))
        t = t[g.status_type_completed.astype(bool) & club]
        G.append(t)
        b = pd.read_parquet(D + f'player_{y}.parquet', columns=['game_id', 'team_id', 'athlete_id', 'minutes', 'did_not_play', 'reason'])
        b = b[b.game_id.isin(t.game_id)]
        b['played'] = ~b.did_not_play & b.minutes.notna()
        b['avail'] = b.played | (b.reason.fillna('').str.upper().str.strip() == "COACH'S DECISION")
        B.append(b[['game_id', 'team_id', 'athlete_id', 'minutes', 'played', 'avail']])
    drops = pd.DataFrame(drops).fillna(0).astype(int)
    return pd.concat(G, ignore_index=True), pd.concat(B, ignore_index=True), drops

# ---------- question 2: rotation, missing share, ratings ----------
def missing_shares(G, B):
    """adds h_miss, a_miss (NaN with no box score or no rotation), h_n, a_n (earlier games)."""
    G = G.sort_values(['date', 'game_id']).reset_index(drop=True)
    box = {k: list(zip(v.athlete_id.values, v.minutes.values, v.played.values, v.avail.values))
           for k, v in B.groupby(['game_id', 'team_id'])}
    out = np.full((len(G), 4), np.nan)
    for _, S in G.groupby('season'):
        stats, ngames, last_team = {}, {}, {}      # stats[team][player] = [games, minutes, index of last game]
        for _, day in S.groupby('date'):
            rows = list(zip(day.index, day.game_id, day.home, day.away))
            for i, gid, h, a in rows:
                for j, t in enumerate((h, a)):
                    n = ngames.get(t, 0)
                    out[i, 2 + j] = n
                    if (gid, t) not in box: continue
                    ok = {p for p, _, _, av in box[gid, t] if av}
                    tot = miss = 0.
                    for p, (g, m, last) in stats.get(t, {}).items():
                        if g >= 5 and m / g >= 10 and last >= n - 20 and last_team[p] == t:
                            tot += m / g
                            if p not in ok: miss += m / g
                    if tot > 0: out[i, j] = miss / tot
            for i, gid, h, a in rows:
                for t in (h, a):
                    n = ngames.get(t, 0)
                    d = stats.setdefault(t, {})
                    for p, m, pl, _ in box.get((gid, t), []):
                        if pl:
                            r = d.setdefault(p, [0, 0., 0]); r[0] += 1; r[1] += m; r[2] = n
                            last_team[p] = t
                    ngames[t] = n + 1
    G[['h_miss', 'a_miss', 'h_n', 'a_n']] = out
    return G

def ratings(G):
    """adds h_rate, a_rate: full-strength ratings from earlier dates only. Returns L and home court per season."""
    G = G.copy()
    hm = np.where(G.h_n < 10, 0, G.h_miss.fillna(0)); am = np.where(G.a_n < 10, 0, G.a_miss.fillna(0))
    dm, hc, y = hm - am, 1. - G.neutral.values, G.margin.values
    G['h_rate'] = np.nan; G['a_rate'] = np.nan
    XtX, Xty, L = np.zeros((2, 2)), np.zeros(2), {}
    hr, ar = np.full(len(G), np.nan), np.full(len(G), np.nan)
    for s, S in G.groupby('season'):
        idx = S.index.values
        teams = {t: k for k, t in enumerate(sorted(set(S.home) | set(S.away)))}
        h = S.home.map(teams).values; a = S.away.map(teams).values
        T = np.zeros((len(S), len(teams))); r = np.arange(len(S)); T[r, h] = 1; T[r, a] = -1
        Z = np.c_[hc[idx], -dm[idx]]; ys = y[idx]
        if XtX.any():
            home, loss = np.linalg.solve(XtX, Xty); L[s] = (loss, home)
            res = ys - Z @ np.array([home, loss])
            d = S.date.values
            for day in np.unique(d):
                e = d < day; now = d == day
                rt = np.linalg.solve(T[e].T @ T[e] + 5 * np.eye(len(teams)), T[e].T @ res[e])
                hr[idx[now]] = rt[h[now]]; ar[idx[now]] = rt[a[now]]
        # add this season to the fit, with its ratings solved out
        P = np.linalg.solve(T.T @ T + 5 * np.eye(len(teams)), T.T)
        XtX += Z.T @ (Z - T @ (P @ Z)); Xty += Z.T @ (ys - T @ (P @ ys))
    G['h_rate'], G['a_rate'] = hr, ar
    return G, L

def add_dog(G):
    """underdog's side. home favoured when spread > 0"""
    G = G.copy(); hf = G.spread > 0
    G['size'] = G.spread.abs()
    G['fav_won'] = np.where(hf, G.margin > 0, G.margin < 0)
    G['surprise'] = np.where(hf, -G.margin, G.margin) + G['size']
    G['big'] = G.used & (G['size'] >= 12)
    G['d_home'] = np.where(~hf & ~G.neutral, 1., 0.)
    if 'h_miss' in G:
        for c in ('miss', 'rate', 'n'):
            G['d_' + c] = np.where(hf, G['a_' + c], G['h_' + c]); G['f_' + c] = np.where(hf, G['h_' + c], G['a_' + c])
    return G

def group(G):
    G = G.copy()
    ok = G.big & (G.season >= 2014) & (G.d_n >= 10) & (G.f_n >= 10) & G.d_miss.notna() & G.f_miss.notna()
    mm, mr = G.d_miss[ok].median(), G.d_rate[ok].median()
    sh, be = G.d_miss > mm, G.d_rate > mr
    G['grp'] = np.select([~ok, be & sh, ~be & ~sh, be & ~sh], ['', 'better short', 'worse whole', 'better whole'], 'worse short')
    return G, mm, mr

def q2(X):
    """X: rows (season, short, size, home, fmiss, surprise)"""
    s = np.unique(X[:, 0]); M = np.c_[X[:, 1:5], (X[:, :1] == s).astype(float)]
    return np.linalg.lstsq(M, X[:, 5], rcond=None)[0][0]

# ---------- question 1 ----------
def fit(sz, n, w, kind):
    """one-parameter curve, many draws at once. n, w: draws x sizes (games, favourite wins)"""
    b = np.full(len(n), .15 if kind == 'logistic' else .085)
    for _ in range(50):
        x = b[:, None] * sz
        if kind == 'logistic':
            p = expit(x); score = ((w - n * p) * sz).sum(1); info = (n * p * (1 - p) * sz**2).sum(1)
        else:
            p = norm.cdf(x); f = norm.pdf(x); v = p * (1 - p)
            score = ((w - n * p) * f / v * sz).sum(1); info = (n * f**2 / v * sz**2).sum(1)
        step = score / info; b = b + step
        if np.abs(step).max() < 1e-12: break
    return b

def q1_parts(cube, sizes, window=5):
    """cube: draws x seasons x sizes x 2 (games, favourite wins). -> per kind the chance table draws x test seasons x big sizes"""
    small = (sizes > 0) & (sizes < 12); big = sizes >= 12; out = {}
    for kind in ('logistic', 'bell'):
        P = []
        for k in range(3, len(SEASONS)):
            c = cube[:, max(0, k - window):k].sum(1)[:, small]
            b = fit(sizes[small], c[..., 0], c[..., 1], kind)
            x = b[:, None] * sizes[big]
            P.append(expit(x) if kind == 'logistic' else norm.cdf(x))
        out[kind] = np.stack(P, 1)
    return out, big

def cube_of(U, sizes, w=None):
    c = np.zeros((len(SEASONS), len(sizes), 2))
    si = U.season.values - 2013; zi = np.searchsorted(sizes, U['size'].values)
    w = np.ones(len(U)) if w is None else w
    np.add.at(c[..., 0], (si, zi), w); np.add.at(c[..., 1], (si, zi), w * U.fav_won.values)
    return c

def pct(a): return np.nanpercentile(a, [2.5, 97.5])
def wider(a, b):
    a, b = pct(a), pct(b); return (a, 'games') if a[1] - a[0] >= b[1] - b[0] else (b, 'seasons')

def analyse(G, draws=DRAWS, seed=SEED):
    """G has gone through add_dog and group"""
    rng = np.random.default_rng(seed)
    U = G[G.used].sort_values(['season', 'game_id']).reset_index(drop=True)
    sizes = np.unique(U['size']); NS = len(SEASONS)
    pos = [np.where(U.season == s)[0] for s in SEASONS]
    W = np.zeros((draws, len(U)), dtype=np.int16)          # how often each game is drawn
    for ix in pos:
        for d in range(draws): W[d, ix] = np.bincount(rng.integers(0, len(ix), len(ix)), minlength=len(ix))
    real = cube_of(U, sizes)[None]; cube = np.stack([cube_of(U, sizes, W[d]) for d in range(draws)])
    ans = {}
    def put(name, v, a, b):
        iv, k = wider(a, b); ans[name] = dict(value=float(v), low=float(iv[0]), high=float(iv[1])); info[name] = (k, pct(a).round(2).tolist(), pct(b).round(2).tolist())
    info = {}
    # Q1
    P0, big = q1_parts(real, sizes); P1, _ = q1_parts(cube, sizes)
    n0, f0 = real[0, 3:, big, 0].T, real[0, 3:, big, 1].T   # test seasons x big sizes
    n1, f1 = cube[:, 3:][:, :, big, 0], cube[:, 3:][:, :, big, 1]
    pick = rng.integers(0, NS - 3, (draws, NS - 3)); r = np.arange(draws)[:, None]
    up = (n0 - f0).sum(1); nn = n0.sum(1)
    put('upset_rate', 100 * up.sum() / nn.sum(), 100 * (n1 - f1).sum((1, 2)) / n1.sum((1, 2)), 100 * up[pick].sum(1) / nn[pick].sum(1))
    for kind, name in (('logistic', 'gap_logistic'), ('bell', 'gap_bell')):
        e0 = (n0 * (1 - P0[kind][0])).sum(); eg = (n1 * (1 - P1[kind])).sum((1, 2)); es = (n0 * (1 - P1[kind])).sum(2)
        put(name, 100 * (up.sum() - e0) / nn.sum(), 100 * ((n1 - f1).sum((1, 2)) - eg) / n1.sum((1, 2)),
            100 * (up[pick] - es[r, pick]).sum(1) / nn[pick].sum(1))
    # beat the spread, all 14 seasons
    cov, tie = (U.big & (U.surprise > 0)).values.astype(float), (U.big & (U.surprise != 0)).values.astype(float)
    ps = rng.integers(0, NS, (draws, NS)); cs = np.array([cov[i].sum() for i in pos]); ts = np.array([tie[i].sum() for i in pos])
    put('beat_spread_12', 100 * cov.sum() / tie.sum(), 100 * (W @ cov) / (W @ tie), 100 * cs[ps].sum(1) / ts[ps].sum(1))
    if 'grp' in U:
        p2 = rng.integers(0, NS - 1, (draws, NS - 1)) + 1
        ws = (U.grp == 'worse short').values.astype(float); sv = np.where(ws > 0, U.surprise, 0.)
        a = np.array([sv[i].sum() for i in pos]); b = np.array([ws[i].sum() for i in pos])
        put('worse_short_average', sv.sum() / ws.sum(), (W @ sv) / (W @ ws), a[p2].sum(1) / b[p2].sum(1))
        m = U.grp.isin(['better short', 'worse whole']).values
        X = np.c_[U.season, U.grp == 'better short', U['size'], U.d_home, U.f_miss, U.surprise].astype(float)[m]
        Wm = W[:, m]; byS = [np.where(X[:, 0] == s)[0] for s in SEASONS]
        put('q2_effect', q2(X), np.array([q2(np.repeat(X, Wm[d], 0)) for d in range(draws)]),
            np.array([q2(X[np.concatenate([byS[k] for k in p2[d]])]) for d in range(draws)]))
    ans.update(games=dict(value=len(U)), underdogs_all=dict(value=int(U.big.sum())), underdogs_tested=dict(value=int((U.big & (U.season >= 2016)).sum())))
    return ans, info

# ---------- made-up games ----------
MINS = np.array([35, 33, 31, 29, 27, 23, 19, 15, 12, 10.5, 14, 6, 3.])   # the last three play only in routs
TRUE_L, SD = 25., 12.
def fake(seed, plant=None):
    rng = np.random.default_rng(seed); G, B = [], []; gid = 0; truth = {}
    for s in SEASONS:
        rate = rng.normal(0, 5.5, 30); rate -= rate.mean()
        tank = rate < -4
        out = np.zeros((30, 13), int)
        for rd in range(82):
            date = pd.Timestamp(s - 1, 10, 20) + pd.Timedelta(days=2 * rd)
            new = rng.random((30, 13)) < np.where(tank & (rd > 55), .07, .02)[:, None]
            out = np.maximum(out - 1, 0); out = np.where((out == 0) & new, rng.geometric(.12, (30, 13)), out)
            miss = (out > 0) @ np.r_[MINS[:10], 0, 0, 0] / MINS[:10].sum()
            o = rng.permutation(30)
            for h, a in zip(o[:15], o[15:]):
                gid += 1; r0 = rate[h] - TRUE_L * miss[h]; r1 = rate[a] - TRUE_L * miss[a]
                line = np.round(2 * (r0 - r1 + 2.5)) / 2; mu = line; dog = a if line > 0 else h; sg = -1 if line > 0 else 1
                if abs(line) >= 12:
                    b, sh = rate[dog] > -6, miss[dog] > .10
                    if plant == 'better short' and b and sh: mu += 4 * sg
                    if plant == 'worse short' and not b and sh: mu += 4 * sg
                    if plant == 'upsets': mu += 4 * sg
                m = np.round(rng.normal(mu, SD)); m = m if m else sg * -1.
                G.append((gid, s, date, h, a, m, line, True, False)); truth[gid] = (rate[h], rate[a])
                for t in (h, a):
                    for p in range(13):
                        inj = out[t, p] > 0; bench = p >= 10 and abs(m) < 20
                        if inj and rng.random() < .7: continue        # not listed at all
                        pl = not inj and not bench
                        B.append((gid, t, t * 100 + p, max(1, MINS[p] + rng.normal(0, 3)) if pl else np.nan, pl, pl or not inj))
    G = pd.DataFrame(G, columns=['game_id', 'season', 'date', 'home', 'away', 'margin', 'spread', 'used', 'neutral'])
    return G, pd.DataFrame(B, columns=['game_id', 'team_id', 'athlete_id', 'minutes', 'played', 'avail']), truth

def fake_one(a):
    seed, plant = a
    G, B, truth = fake(seed, plant); G = missing_shares(G, B); G, L = ratings(G); G, mm, mr = group(add_dog(G))
    late = G[(G.season > 2013) & (G.h_n >= 10)]
    err = np.sqrt(np.mean((late.h_rate - late.game_id.map(lambda i: truth[i][0]))**2))
    ans, info = analyse(G, 200, seed)
    return dict(plant=str(plant), n=ans['underdogs_all']['value'], L=np.mean([v[0] for v in L.values()]), rate_err=err, mid=mm,
                **{k: ans[k]['value'] for k in ('gap_logistic', 'gap_bell', 'q2_effect', 'worse_short_average', 'beat_spread_12')},
                U1=(min(ans['gap_logistic']['low'], ans['gap_bell']['low']) > 0) or (max(ans['gap_logistic']['high'], ans['gap_bell']['high']) < 0),
                U2=ans['q2_effect']['low'] > 0)

def fake_curves():
    """known true curves, 40 studies each: gap should be 0, or 4 when planted"""
    for true in ('logistic', 'bell'):
        for add in (0, .04):
            r = []
            for k in range(40):
                rng = np.random.default_rng(1000 + k); n = 1230 * 14
                z = np.minimum(np.round(np.abs(rng.normal(0, 7.2, n)) * 2) / 2, 20)
                p = expit(.16 * z) if true == 'logistic' else norm.cdf(z / 11.5); p = p - add * (z >= 12)
                w = rng.random(n) < p
                G = pd.DataFrame(dict(game_id=range(n), season=np.repeat(SEASONS, 1230), spread=z, margin=np.where(w, 5., -5.), used=True, neutral=False))
                a, _ = analyse(add_dog(G), 200, k); r.append([a['gap_logistic']['value'], a['gap_bell']['value'], a[f'gap_{true}']['low'] <= 100 * add <= a[f'gap_{true}']['high']])
            print('true curve', true, 'planted', 100 * add, 'mean gap logistic, bell, coverage by the true curve:', np.mean(r, 0).round(2), flush=True)

if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'fake':
        from multiprocessing import Pool
        fake_curves()
        with Pool(4) as p: R = pd.DataFrame(p.map(fake_one, [(i, pl) for pl in (None, 'better short', 'worse short', 'upsets') for i in range(12)]))
        print(R.groupby('plant', sort=False).mean().round(3).T.to_string())
    else:
        G, B, drops = load()
        print(drops.to_string()); print(drops.sum().to_string())
        G = missing_shares(G, B); G, L = ratings(G); G, mm, mr = group(add_dog(G))
        print('cost of missing players (L) and home court by season', {k: np.round(v, 2).tolist() for k, v in L.items()})
        U = G[G.used]; print('used', len(U), 'big', U.big.sum(), 'tested', (U.big & (U.season >= 2016)).sum())
        print(U[U.big].groupby('season').size().to_dict())
        b = U[U.big & (U.season >= 2014)]
        print('big from 2014', len(b), 'under 10 earlier games', ((b.d_n < 10) | (b.f_n < 10)).sum(), 'no box/rotation', (b.d_miss.isna() | b.f_miss.isna()).sum(), 'no box, 10+ games', ((b.d_n >= 10) & (b.f_n >= 10) & (b.d_miss.isna() | b.f_miss.isna())).sum(), 'grouped', (b.grp != '').sum())
        print('middle missing %', 100 * mm, 'middle rating', mr)
        print(b[b.grp != ''].groupby('grp').agg(n=('game_id', 'size'), rating=('d_rate', 'mean'), above_avg=('d_rate', lambda x: (x > 0).sum()), missing=('d_miss', 'mean'), fav_missing=('f_miss', 'mean'), size=('size', 'mean')).round(3).to_string())
        fs = U[(U.season <= 2015) & (U['size'] > 0)]; print('favourites win in fitting seasons', fs.fav_won.mean())
        if mode == 'count': sys.exit()
        for d, lab in (('2023-04-02', 'POR +19.5, SAS +16'), ('2022-01-03', 'DET +17'), ('2020-08-04', 'BKN +18.5')):
            x = G[(G.date == d) & (G['size'] >= 12)]; print(lab, x[['spread', 'margin', 'used']].values.tolist())
        ans, info = analyse(G)
        g = G[G.used].grp.value_counts()
        ans['middle_missing'] = dict(value=float(100 * mm)); ans['better_short_games'] = dict(value=int(g['better short'])); ans['worse_whole_games'] = dict(value=int(g['worse whole']))
        order = [w['name'] for w in json.load(open(HERE + 'wanted.json'))]
        json.dump({k: ans[k] for k in order}, open(HERE + 'answers.json', 'w'), indent=1)
        for k in order: print(k, ans[k], info.get(k, ''))
