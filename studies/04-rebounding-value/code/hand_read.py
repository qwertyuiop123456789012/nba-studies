"""Print 50 random live misses with the plays that follow, to be read by hand (plan, "Before any result", step 2).

Run: python3 hand_read.py ~/nba-reruns/04-rebounding-value/data
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from build import KINDS, load

data = Path(sys.argv[1]).expanduser(); rng = np.random.default_rng(20261229)
bad = set(pd.read_csv(data / "built/dropped.csv").game_id)
years = np.sort(rng.integers(2007, 2024, 50)); k = 0
for y in np.unique(years):
    m = pd.read_parquet(data / f"built/miss_{y}.parquet"); m = m[~m.game_id.astype(int).isin(bad)]; d = load(data, y)
    for _, x in m.sample((years == y).sum(), random_state=int(y)).iterrows():
        k += 1; short = lambda t: "SHOOTERS" if t == x.team else "others" if t == x.opp else "-"
        print(f"\n#{k} {y} {KINDS[x.kind]}, {x.dist:.0f} ft: {'OFFENSIVE' if x.oreb else 'DEFENSIVE'} rebound{'' if x.named else ' (team)'}; to the end of that possession: shooters {x.own_pts:.0f}, others {x.opp_pts:.0f}; net, one more possession if offensive: {x.net:+.0f}")
        p = d.iloc[x.row:min(x.row + 14, len(d))]; end = None
        for i, r in p.iterrows():
            if r.type_text and "Substitution" in r.type_text:
                continue
            print(f"   {'>' if i == x.reb_row else ' '} Q{r.period_number} {r.start_quarter_seconds_remaining:5.0f} poss {r.possession_number:4.0f} {short(r.team_id):8s} {str(r.type_text).strip()[:22]:22s} {str(r.text).strip()[:70]}".replace("\n", " "))
            if r.possession_number > d.possession_number.iloc[x.reb_row] + 1:
                break
