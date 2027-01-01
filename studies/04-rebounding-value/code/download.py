"""Download the raw files for study 04 (play-by-play and team box scores), and count games by season.

Files are named by the year a season ends: 2007 = 2006-07. They go in a data folder OUTSIDE this repo.
Prints counts only. No points or results are read.

Run: python3 download.py ~/nba-reruns/04-rebounding-value/data
"""
import sys
import urllib.request
from pathlib import Path
import pandas as pd

BASE = "https://github.com/sportsdataverse/sportsdataverse-data/releases/download/"
FILES = {"pbp": "espn_nba_pbp/play_by_play_{y}.parquet", "tb": "espn_nba_team_boxscores/team_box_{y}.parquet"}
YEARS = range(2007, 2028)


def main(folder):
    folder = Path(folder).expanduser(); folder.mkdir(parents=True, exist_ok=True)
    for kind, name in FILES.items():
        for y in YEARS:
            f = folder / f"{kind}_{y}.parquet"
            if not f.exists():
                part = f.with_suffix(".part")
                urllib.request.urlretrieve(BASE + name.format(y=y), part); part.rename(f)
                print("downloaded", f.name)
    print("\nseason   play-by-play games   box score games   in both   teams   dates")
    for y in YEARS:
        p = pd.read_parquet(folder / f"pbp_{y}.parquet", columns=["game_id", "season_type", "home_team_id", "away_team_id", "game_date"])
        p = p[p.season_type == 2].drop_duplicates("game_id")
        n = pd.concat([p.home_team_id, p.away_team_id]).value_counts()
        real = set(n[n > 8].index)                       # All-Star teams play one game
        p = p[p.home_team_id.isin(real) & p.away_team_id.isin(real)]
        b = pd.read_parquet(folder / f"tb_{y}.parquet", columns=["game_id", "season_type"])
        b = set(b[b.season_type == 2].game_id.astype(int))
        ids = set(p.game_id.astype(int))
        print(f"{y - 1}-{y % 100:02d} {len(ids):15d} {len(b):18d} {len(ids & b):12d} {len(real):7d}   {str(p.game_date.min())[:10]} to {str(p.game_date.max())[:10]}")


if __name__ == "__main__":
    main(sys.argv[1])
