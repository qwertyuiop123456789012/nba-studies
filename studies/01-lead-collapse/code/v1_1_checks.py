"""Numbers added in paper v1.1. Everything here was in plan-h1.md but missing from paper v1.0. Prints to the screen only.
Needs out/games.parquet (build.py)."""
from survival import *
G=pd.read_parquet('out/games.parquet');G['spread']=G.spread.astype(float)
A=G[(G.season_type==2)&G.season.between(2013,2026)];M=A[A.ok&A.spread.notna()]

print('--- dropped games, by the first reason that applies')
left=A
for why,bad in(('no play-by-play',lambda d:~d.has_pbp),('a period missing',lambda d:~d.ok_periods),('final score or home team disagrees',lambda d:~d.ok_final),('no spread',lambda d:d.spread.isna())):
    b=bad(left);print(f'{why:36s}',int(b.sum()));left=left[~b]
print('completed',len(A),'used',len(M),'dropped',len(A)-len(M));assert len(left)==len(M)

print('--- leads of 16 to 24, with no strength control')
for cp in CPS:
    q=leader(M,cp);print(f"{NAME[cp]:17s} n={len(q)} average lead {q.L.mean()+20:.2f} average final margin {q.y.mean():.2f} | at a lead of exactly 20: {band(M,cp,None,B=2)['est']:.2f}")

print('--- up 20, even teams: games resampled within season, as the plan says (band() resamples them all together)')
def within(d,cp,B=2000,seed=2):
    q=leader(d,cp);s=codes(q);k=s.max()+1;Q=q[['y','L','c']].to_numpy(float);by=[np.flatnonzero(s==j) for j in range(k)]
    def f(i):
        D=np.eye(k)[s[i]][:,1:];D=D-D.mean(0);return np.linalg.lstsq(np.column_stack([np.ones(len(i)),Q[i,1],Q[i,2],D]),Q[i,0],rcond=None)[0][0]
    r=np.random.default_rng(seed);bs=[f(np.concatenate([b[r.integers(0,len(b),len(b))] for b in by])) for _ in range(B)];return f(np.arange(len(Q))),*np.percentile(bs,[2.5,97.5])
for cp in CPS: print(f'{NAME[cp]:17s}','%.2f [%.2f, %.2f]'%within(M,cp))
