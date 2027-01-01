"""100 jump shots drawn from the camera data, for marking by eye who went to the glass. The drawings hide whether the shot was good,
who got the ball, the teams and the players' names, and they stop when the ball reaches the rim.

python3 draw_marks.py     writes ../marking/sheet-01.png ... and ../marking/key.csv (which shot is which; look only after marking)

How to mark. Offense is orange (S = shooter, A to D = teammates, sorted by nothing in particular), defense is gray. The thin tail is the
path from the moment the ball left the hand to the moment it reached the rim; the letter sits where the player ended.
Write down the letters of the players who WENT TO THE GLASS: by the end the player has run in towards the basket, or was already close to it
and stayed to rebound. A player who stands outside, drifts, or runs back did not go.
"""
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Arc, Circle, Rectangle
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]; OUT = Path("~/nba-reruns/06-crash-cost").expanduser(); HERE = Path(__file__).resolve().parents[1] / "marking"


def jumpers(s):
    """The shots the study is about: 15 to 30 feet in the play-by-play, seen in full, and at the listed distance to within 4 feet."""
    return s[(s.status == "ok") & s.listed.between(15, 30) & ((s.distance - s.listed).abs() <= 4) & s.flight.between(.6, 1.6) & (s.frames > .9)]


def court(a):
    k = dict(fill=False, ec="#b8b8b8", lw=.7)
    a.add_patch(Rectangle((-5.25, -25), 47, 50, **k)); a.add_patch(Rectangle((-5.25, -8), 19, 16, **k)); a.add_patch(Circle((0, 0), .75, ec="k", fill=False, lw=1.2))
    a.add_patch(Arc((0, 0), 47.5, 47.5, theta1=-68, theta2=68, ec="#b8b8b8", lw=.7)); a.plot([-5.25, 8.9], [22, 22], c="#b8b8b8", lw=.7); a.plot([-5.25, 8.9], [-22, -22], c="#b8b8b8", lw=.7)
    a.set(xlim=(-6, 42.5), ylim=(-25.5, 25.5), aspect="equal"); a.axis("off")


if __name__ == "__main__":
    s = jumpers(pd.read_parquet(OUT / "shots.parquet")).sample(100, random_state=60).reset_index(drop=True); p = pd.read_parquet(OUT / "players.parquet")
    HERE.mkdir(exist_ok=True); rng = np.random.default_rng(60); key = []
    for n in range(0, 100, 10):
        f, ax = plt.subplots(2, 5, figsize=(16, 7.2)); f.subplots_adjust(0, 0, 1, .97, .01, .05)
        for a, (i, e) in zip(ax.flat, s.iloc[n:n + 10].iterrows()):
            court(a); q = p[(p.game == e.game) & (p.action == e.action)]; mates = q[(q.offense == 1) & (q.shooter == 0)].sample(frac=1, random_state=int(rng.integers(1e9)))
            names = {r.player: c for r, c in zip(mates.itertuples(), "ABCD")}; names[e.shooter] = "S"
            for r in q.itertuples():
                c = "#d95f02" if r.offense else "#8a8a8a"; a.plot([r.x0, r.xm, r.x1], [r.y0, r.ym, r.y1], c=c, lw=1.6); a.plot(r.x0, r.y0, ".", c=c, ms=3)
                a.plot(r.x1, r.y1, "o", c=c, ms=11 if r.offense else 6)
                if r.offense:
                    a.text(r.x1, r.y1, names[r.player], ha="center", va="center", fontsize=8, color="w", weight="bold"); key.append((i + 1, e.game, e.action, r.player, names[r.player]))
            a.set_title(str(i + 1), fontsize=13, weight="bold", pad=0)
        f.savefig(HERE / f"sheet-{n // 10 + 1:02d}.png", dpi=95); plt.close(f)
    pd.DataFrame(key, columns=["shot", "game", "action", "player", "letter"]).sort_values(["shot", "letter"]).to_csv(HERE / "key.csv", index=False)
