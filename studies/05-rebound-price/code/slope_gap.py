"""The DREB% slope minus the OREB% slope on net rating, with its interval. Same regression, redraws and seed as study 04's v2_puzzle.py.
The paper quotes this difference, and no saved result held it.   python3 slope_gap.py   writes ~/nba-reruns/05-rebound-price/slope_gap.json"""
import json
import sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parents[1] / "04-rebounding-value/code"))
import v2_base as V                                                # noqa: E402
import v2_puzzle as Z                                              # noqa: E402

t, own = Z.rows(); out = {}
for name, years in (("main", V.MAIN), ("later", [2024, 2025, 2026])):
    p = Z.panel(t, own, years); X = Z.percents(p)[0]; Y = Z.outcomes(p)[0]["net"][0][..., None]; T, S = X.shape[:2]; rng = np.random.default_rng(4); a, b = np.ones(T), np.ones(S)
    f = lambda w, v: Z.fit(X, X, Y, w, v, False)[:, 0]                                                               # noqa: E731
    e = f(a, b); d1 = np.array([f(w, b) for w in rng.multinomial(T, a / T, Z.B).astype(float)]); d2 = np.array([f(a, v) for v in rng.multinomial(S, b / S, Z.B).astype(float)])
    old = json.loads(Path("~/nba-reruns/04-rebounding-value/out/v2/puzzle.json").expanduser().read_text())[name]["C1_C2"]["both"]; assert np.allclose(e, [old["OREB%"]["net"][0], old["DREB%"]["net"][0]], atol=1e-9)
    print(name, "draws", Z.B, "levels", Z.wide(e, d1, d2).round(3).tolist(), "saved", [np.round(old[k]["net"], 3).tolist() for k in ("OREB%", "DREB%")])
    g = lambda x: x[..., 1] - x[..., 0]; out[name] = Z.wide(g(e), g(d1), g(d2)).tolist()                                # noqa: E731
Path("~/nba-reruns/05-rebound-price/slope_gap.json").expanduser().write_text(json.dumps(out)); print(out)
