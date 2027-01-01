"""Study 03, step 1 of "Before any result": count massive underdogs, with no results attached.
Run: python count.py <data folder> <output folder>

What it reads from results, and why: past final margins feed the full-strength ratings (earlier games only), as the plan says.
It never works out who won a massive-underdog game or how anyone did against the spread. The tables it saves have no margin in them."""
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd

SEASONS = range(2013, 2027)          # named by the year they end: 2012-13 to 2025-26
BIG, PULL = 12, 5                    # points for a massive underdog; average games added to each rating

def games(folder, y, kind=2):
    """Regular-season games in time order, with study 01's exclusions marked. Cup finals are left out."""
    s = pd.read_parquet(folder / f'sched_{y}.parquet')
    s = s[(s.season_type == kind) & s.status_type_completed.astype(bool)].drop_duplicates('game_id').copy()
    for c in ('game_id', 'home_id', 'away_id', 'home_score', 'away_score'): s[c] = pd.to_numeric(s[c]).astype('int64')
    s = s[s.home_id.between(1, 30) & s.away_id.between(1, 30)]
    cup = s.notes_headline.fillna('').str.contains(r'NBA Cup.*(?:Championship|Final$)|In-Season Tournament.*(?:Championship|Final$)', case=False, regex=True) if 'notes_headline' in s else False
    d = pd.read_parquet(folder / f'pbp_{y}.parquet', columns=['game_id', 'period_number', 'home_score', 'away_score', 'order_index', 'home_team_id', 'home_team_spread', 'home_favorite'])
    d['game_id'] = d.game_id.astype('int64'); d = d.sort_values(['game_id', 'order_index']); g = d.groupby('game_id')
    p = pd.DataFrame({'h': g.home_score.max(), 'a': g.away_score.max(), 'home_pbp': g.home_team_id.first(), 'spread': g.home_team_spread.first(), 'home_fav': g.home_favorite.first()})
    p['periods'] = d[d.period_number <= 4].groupby('game_id').period_number.nunique()
    three = d[d.period_number <= 3].groupby('game_id'); p['q3'] = three.home_score.max() - three.away_score.max()
    s = s.assign(cup=cup, when=pd.to_datetime(s.game_date_time)).merge(p, left_on='game_id', right_index=True, how='left')
    why = np.select([s.cup, s.h.isna(), s.periods != 4, (s.h != s.home_score) | (s.a != s.away_score) | (s.home_pbp != s.home_id), s.spread.isna()],
                    ['NBA Cup final', 'no play-by-play', 'a period is missing', 'final score disagrees', 'no spread'], 'used')
    s = s.assign(why=why, season=y, margin=s.home_score - s.away_score, neutral=s.neutral_site.fillna(False).astype(bool))
    if y == 2020: s['neutral'] |= s.when >= pd.Timestamp('2020-07-29', tz=s.when.dt.tz)      # the restart was on one site, which the schedule file does not mark
    return s.sort_values(['when', 'game_id'])[['game_id', 'season', 'when', 'home_id', 'away_id', 'neutral', 'margin', 'spread', 'home_fav', 'why', 'q3']].reset_index(drop=True)

def boxes(folder, y):
    """{(game, team): {player: minutes, or why he didn't play}}"""
    d = pd.read_parquet(folder / f'player_{y}.parquet', columns=['game_id', 'season_type', 'team_id', 'athlete_id', 'minutes', 'did_not_play', 'reason'])
    d = d[(d.season_type == 2) & d.athlete_id.notna()]; out = defaultdict(dict)
    words = d.reason.fillna('').str.upper().str.replace('’', "'")
    for g, t, p, m, dnp, r in zip(d.game_id.astype('int64'), d.team_id.astype(int), d.athlete_id.astype('int64'), d.minutes, d.did_not_play.astype(str) == 'True', words):
        out[g, t][p] = ('coach' if 'COACH' in r else 'out') if dnp else (float(m) if m == m else 'no minutes')
    return out

def missing(G, box, window=20, absent=('out', 'not listed'), score=None):
    """For each game and side: the share of the usual rotation's minutes that is unavailable tonight. Earlier games only.
    With score ({(game, team): {player: Game Score}}), also the Game Score per minute of the rotation players who are available."""
    log, played, team_now, count, rows = defaultdict(dict), defaultdict(int), {}, defaultdict(int), []       # log: {team: {player: [games, minutes, Game Score, last game]}}
    for x in G.itertuples():
        for side, t in (('home', x.home_id), ('away', x.away_id)):
            tonight = box.get((x.game_id, t)); n = played[t]; share = left = np.nan
            rot = {p: v[1] / v[0] for p, v in log[t].items() if v[0] >= 5 and v[1] >= 10 * v[0] and v[3] > n - window and team_now[p] == t}
            if tonight and rot:
                state = {p: tonight.get(p, 'not listed') for p in rot}; gone = [p for p, v in state.items() if v in absent]
                share = sum(rot[p] for p in gone) / sum(rot.values())
                here = [p for p in rot if p not in gone]
                if score is not None and here: left = sum(rot[p] * log[t][p][2] / log[t][p][1] for p in here) / sum(rot[p] for p in here)
                if n >= 10:
                    for v in state.values(): count[v if isinstance(v, str) else 'played'] += 1
            rows.append((x.game_id, side, n, share, bool(tonight), left))
        for t in (x.home_id, x.away_id):                       # tonight joins the record only after both sides are done
            played[t] += 1; now = (score or {}).get((x.game_id, t), {})
            for p, m in box.get((x.game_id, t), {}).items():
                if not isinstance(m, str): v = log[t].setdefault(p, [0, 0., 0., 0]); v[0] += 1; v[1] += m; v[2] += now.get(p, 0); v[3] = played[t]; team_now[p] = t
    R = pd.DataFrame(rows, columns=['game_id', 'side', 'before', 'share', 'has_box', 'left']).pivot(index='game_id', columns='side'); R.columns = [f'{b}_{a}' for a, b in R.columns]
    return G.merge(R, left_on='game_id', right_index=True), dict(count)

def design(G):
    n = len(G); T = np.zeros((n, 31)); T[np.arange(n), G.home_id] = 1; T[np.arange(n), G.away_id] -= 1
    m = {s: G[f'{s}_share'].where(G[f'{s}_before'] >= 10, 0).fillna(0).to_numpy() for s in ('home', 'away')}
    return T, np.column_stack([1. - G.neutral, m['away'] - m['home']])                 # home court, and L's term

def cost_parts(G, y):
    """One season's share of the sums behind home court and L, with a pulled rating for every team. y: one margin per game, or a column per made-up study."""
    T, X = design(G); inv = np.linalg.inv(T.T @ T + PULL * np.eye(31)); return X.T @ X - X.T @ T @ inv @ T.T @ X, X.T @ y - X.T @ T @ inv @ (T.T @ y)

def costs(past):
    """Home court and L from earlier seasons."""
    P = [cost_parts(G, G.margin.to_numpy(float)) for G in past]; return np.linalg.solve(sum(p[0] for p in P), sum(p[1] for p in P))

def rate(G, y):
    """Each side's rating before each game, from this season's earlier days only. y: margins with home court and absences taken out."""
    T, _ = design(G); day = (G.when - pd.Timedelta(hours=10)).dt.date.to_numpy(); h, a = G.home_id.to_numpy(), G.away_id.to_numpy(); A, b = PULL * np.eye(31), np.zeros((31,) + y.shape[1:]); home, away = np.zeros(y.shape), np.zeros(y.shape)
    for d in pd.unique(day):
        i = np.flatnonzero(day == d); r = np.linalg.solve(A, b); home[i], away[i] = r[h[i]], r[a[i]]; A += T[i].T @ T[i]; b += T[i].T @ y[i]
    return home, away

def ratings(G, cost):
    home, away = rate(G, G.margin.to_numpy(float) - design(G)[1] @ cost); return G.assign(home_rating=home, away_rating=away)

def underdogs(G, big=BIG):
    """One row per massive underdog. No margin, no winner."""
    G = G[(G.why == 'used') & (G.spread.abs() >= big)]; dog_home = G.spread < 0; me, op = np.where(dog_home, 'home', 'away'), np.where(dog_home, 'away', 'home')
    pick = lambda side, c: np.where(side == 'home', G[f'home_{c}'], G[f'away_{c}'])
    return pd.DataFrame({'game_id': G.game_id, 'season': G.season, 'size': G.spread.abs(), 'home': (dog_home & ~G.neutral).astype(int), 'neutral': G.neutral.astype(int), 'missing': pick(me, 'share'), 'fav_missing': pick(op, 'share'),
                         'rating': pick(me, 'rating'), 'fav_rating': pick(op, 'rating'), 'before': np.minimum(G.home_before, G.away_before), 'boxes': G.home_has_box & G.away_has_box, 'left': pick(me, 'left').astype(float)})

def groups(U, cut=None):
    """The plan's four groups, cut at the two middles, or at given ones. 2013-14 on, both teams with 10 earlier games."""
    Q = U[(U.season >= 2014) & (U.before >= 10) & U.boxes & U.missing.notna() & U.fav_missing.notna()].copy(); mm, mr = cut or (Q.missing.median(), Q.rating.median())
    Q['group'] = np.where(Q.rating > mr, 'better', 'worse') + np.where(Q.missing > mm, ' and short-handed', ' and whole'); return Q, mm, mr

def one(job):
    folder, y = job; G, count = missing(games(folder, y), boxes(folder, y)); return G, count

def build(folder):
    with ProcessPoolExecutor(4) as ex: R = list(ex.map(one, [(folder, y) for y in SEASONS]))
    G = [r[0] for r in R]; G = [G[0].assign(home_rating=np.nan, away_rating=np.nan)] + [ratings(G[i], costs(G[:i])) for i in range(1, len(G))]
    return pd.concat(G, ignore_index=True), {y: r[1] for y, r in zip(SEASONS, R)}

if __name__ == '__main__':
    folder, out = (Path(a).expanduser() for a in sys.argv[1:3]); out.mkdir(parents=True, exist_ok=True); A, state = build(folder); name = lambda y: f'{y-1}-{y % 100:02d}'
    print('GAMES'); print(pd.crosstab(A.season.map(name), A.why, margins=True).to_string())
    used = A[A.why == 'used']; print('\nsign of the spread agrees with the home_favorite column:', f"{((used.spread > 0) == used.home_fav.astype(bool))[used.spread != 0].mean():.4f}", '| spread of zero:', int((used.spread == 0).sum()))
    c = used.spread.value_counts(); print('most common spreads (home side):', {float(k): int(v) for k, v in c.head(8).items()}); print('biggest spread:', used.spread.abs().max(), '| not a whole or half point:', int((used.spread * 2 % 1 != 0).sum()))
    U = underdogs(A); U['band'] = pd.cut(U['size'], [0, 14.75, 99], labels=['12 to 14.5', '15 or more']); t = pd.crosstab(U.season.map(name), U.band, margins=True); print('\nMASSIVE UNDERDOGS'); print(t.to_string())
    print('test seasons for U1, 2015-16 on:', int((U.season >= 2016).sum()), '| at home', int(U.home.sum()), '| neutral floor', int(U.neutral.sum()))
    Q, mm, mr = groups(U); print(f'\nQ2 GROUPS, 2013-14 on. {len(Q)} games. Left out: {int(((U.season >= 2014) & (U.before < 10)).sum())} with fewer than 10 earlier games, {int(((U.season >= 2014) & (U.before >= 10)).sum()) - len(Q)} with no box score or rotation')
    print(f'middle missing share {100*mm:.1f}%  (the plan stops the work above 15%) | middle rating {mr:.2f}')
    print(Q.groupby('group').agg(games=('size', 'count'), missing=('missing', 'mean'), least=('missing', 'min'), most=('missing', 'max'), rating=('rating', 'mean'), above_average=('rating', lambda v: (v > 0).sum()), spread=('size', 'mean'), fav_missing=('fav_missing', 'mean'), home=('home', 'mean')).round(3).to_string())
    print('by season:'); print(pd.crosstab(Q.season.map(name), Q.group).to_string()); print('missing and rating go together:', round(Q.missing.corr(Q.rating), 2))
    W = pd.DataFrame(state).T; W.index = [name(y) for y in W.index]; n = W.sum(axis=1); print('\nUSUAL ROTATION, every game: what each player was, % of player-games'); print((100 * W.div(n, axis=0)).round(1).assign(player_games=n.astype(int)).to_string())
    assert not {'margin', 'win', 'surprise'} & set(U.columns); U.drop(columns=['band', 'left']).to_parquet(out / 'underdogs.parquet'); Q.to_parquet(out / 'q2_groups.parquet')
