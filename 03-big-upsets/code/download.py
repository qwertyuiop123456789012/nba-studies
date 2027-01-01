"""Study 03: download the raw data. Run: python download.py <data folder outside the repo>
About 370 MB from sportsdataverse on GitHub, 2012-13 to 2025-26. Files already there are kept. 2026-27 is never downloaded."""
import sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

BASE = 'https://github.com/sportsdataverse/sportsdataverse-data/releases/download/'
KINDS = {'pbp': 'espn_nba_pbp/play_by_play', 'sched': 'espn_nba_schedules/nba_schedule', 'player': 'espn_nba_player_boxscores/player_box'}

def get(job):
    url, path = job
    if path.exists(): return f'kept        {path.name}'
    part = path.with_suffix('.part'); urllib.request.urlretrieve(url, part); part.rename(path)
    return f'downloaded  {path.name}  {path.stat().st_size / 1e6:.1f} MB'

if __name__ == '__main__':
    folder = Path(sys.argv[1]).expanduser(); folder.mkdir(parents=True, exist_ok=True)
    jobs = [(f'{BASE}{where}_{y}.parquet', folder / f'{kind}_{y}.parquet') for kind, where in KINDS.items() for y in range(2013, 2027)]
    with ThreadPoolExecutor(4) as ex:
        for line in ex.map(get, jobs): print(line)
