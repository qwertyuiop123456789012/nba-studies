"""EXPLORATORY, not in the locked plan. Counts only: how often is a made shot in the sample followed by a timeout before the next play?
Also lists the plays from which panel (b) of the paper's first figure was chosen. Nothing is re-estimated.
python3 timeouts.py   writes ~/nba-reruns/06-crash-cost/timeouts.json"""
import gzip
import json
import re
import sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]; sys.path.insert(0, str(HERE))
import crash as K                                                  # noqa: E402

OUT = Path("~/nba-reruns/06-crash-cost").expanduser(); DEAD = ("timeout", "substitution")


def left(x):
    """Seconds left in the period, from a clock such as PT09M49.00S."""
    m = re.match(r"PT(\d+)M([\d.]+)S", x["clock"]); return 60 * int(m[1]) + float(m[2])


def actions(o):
    if isinstance(o, dict):
        if isinstance(o.get("actions"), list):
            return o["gameId"], o["actions"]
        for v in o.values():
            r = actions(v)
            if r:
                return r
    return None


if __name__ == "__main__":
    d, _, _ = K.study(); makes = d[d.made == 1].copy(); want = set(makes.game); after = {}
    for p in (ROOT / "data/tracking/raw/camera_match").glob("PlayByPlayV3-*.gz"):
        r = actions(json.loads(gzip.open(p, "rt").read()))
        if not r or r[0] not in want:
            continue
        a = r[1]; home = away = 0
        for i, x in enumerate(a):
            before = (home, away); home, away = int(x["scoreHome"] or 0) or home, int(x["scoreAway"] or 0) or away
            n, gap = [], None
            for y in a[i + 1:]:                                    # everything between the shot and the next play
                t = (y["actionType"] or "").lower(); n.append("timeout" if "timeout" in t or "timeout" in (y["description"] or "").lower() else t)
                if n[-1] == "timeout" and gap is None:
                    gap = left(x) - left(y)
                if n[-1] not in DEAD:
                    break
            after[r[0], x["actionNumber"], x["actionType"]] = (n[:-1], abs(before[0] - before[1]), x["description"], gap)
    g = [after.get((a, b, "Made Shot")) for a, b in zip(makes.game, makes.action)]; print("makes", len(makes), "matched", sum(x is not None for x in g)); ok = np.array([x is not None for x in g]); makes = makes[ok]; g = [x for x in g if x]
    makes["timeout"] = ["timeout" in x[0] for x in g]; makes["dead"] = [len(x[0]) > 0 for x in g]; makes["margin"] = [x[1] for x in g]; makes["text"] = [x[2] for x in g]; k = makes.n.clip(upper=3); late = (makes.period == 4) & (makes.sec <= 180)
    gap = np.array([x[3] for x in g if x[3] is not None]); assert len(gap) == makes.timeout.sum()
    out = {"seconds from the basket to the timeout": {"0": int((gap <= 0).sum()), "up to 2": int((gap <= 2).sum()), "2 to 4": int(((gap > 2) & (gap <= 4)).sum()), "over 4": int((gap > 4).sum()), "all": len(gap)}, "makes": len(makes), "share followed by a timeout": makes.timeout.mean(), "by number crashing": {int(i): v for i, v in makes.timeout.groupby(k).mean().items()}, "last 3 minutes of the fourth quarter": [int(late.sum()), makes.timeout[late].mean()]}
    P = pd.read_parquet(OUT / "players.parquet"); P = P[(P.offense == 1) & (P.shooter == 0)]; d0, d1 = np.hypot(P.x0, P.y0), np.hypot(P.x1, P.y1); ran = P[K.went(d0, d1) & (d0 > 8)].groupby(["game", "action"]).size()
    c = makes[late & (makes.margin <= 5) & ~makes.dead & makes.three.astype(bool)]; c = c[[ran.get((a, b), 0) == 2 for a, b in zip(c.game, c.action)]]; out["candidates for the figure"] = len(c); print(c[["game", "action", "sec", "margin", "text"]].to_string())
    (OUT / "timeouts.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
