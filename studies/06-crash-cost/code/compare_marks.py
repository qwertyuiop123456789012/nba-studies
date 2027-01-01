"""How often the rule for "went to the glass", the owner's marks and Claude's marks agree, teammate by teammate (4 on each of 100 shots).
The rule was picked on the 50 odd shots, from Claude's marks, so the 50 even shots are the fair check. 95% intervals redraw whole shots.

python3 compare_marks.py     writes ../marking/agreement.json
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from crash import study, went
from mark_page import HERE, shots

L = list("ABCD"); rng = np.random.default_rng(6)


def marks(name):
    d = pd.read_csv(HERE / name, keep_default_na=False).sort_values("shot"); assert list(d.shot) == list(range(1, 101)), name
    return np.array([[c in w for c in L] for w in d.went])


P = np.array([[r[1:] for r in s if r[0] in L] for s in shots()]); d0, d1 = np.hypot(P[..., 0], P[..., 1]), np.hypot(P[..., 4], P[..., 5])
M = {"rule": went(d0, d1), "rule, 10 feet": went(d0, d1, near=10), "owner": marks("marks-owner.csv"), "claude": marks("marks-claude.csv")}
even = np.arange(1, 101) % 2 == 0; SETS = {"even 50": even, "odd 50": ~even, "all 100": even | True}


def stats(a, b):
    """a is judged against b."""
    agree = (a == b).mean(); pa, pb = a.mean(), b.mean(); chance = pa * pb + (1 - pa) * (1 - pb)
    return dict(agree=100 * agree, kappa=(agree - chance) / (1 - chance), extra=int((a & ~b).sum()), missed=int((~a & b).sum()), same_count=100 * (a.sum(1) == b.sum(1)).mean(), mean_a=a.sum(1).mean(), mean_b=b.sum(1).mean())


if __name__ == "__main__":
    res = {}
    for s, k in SETS.items():
        for a, b in (("rule", "claude"), ("rule", "owner"), ("claude", "owner")):
            x, y = M[a][k], M[b][k]; r = stats(x, y); draw = [stats(x[i], y[i]) for i in rng.integers(0, len(x), (4000, len(x)))]
            for v in ("agree", "kappa"): r[v + "_ci"] = [float(q) for q in np.percentile([z[v] for z in draw], [2.5, 97.5])]
            r["always stayed"] = 100 * float((~y).mean()); res[f"{s}: {a} against {b}"] = {n: (v if isinstance(v, (int, list)) else float(v)) for n, v in r.items()}
            print(f"{s:8s} {a:6s} vs {b:6s} agree {r['agree']:.1f} [{r['agree_ci'][0]:.1f}, {r['agree_ci'][1]:.1f}]  kappa {r['kappa']:.2f} [{r['kappa_ci'][0]:.2f}, {r['kappa_ci'][1]:.2f}]  {a} only {r['extra']}, {b} only {r['missed']}  same count {r['same_count']:.0f}%  mean {r['mean_a']:.2f} v {r['mean_b']:.2f}  'stayed' scores {r['always stayed']:.1f}")
    R, W, O = M["rule"], M["rule, 10 feet"], M["owner"]; i = np.random.default_rng(6).integers(0, 100, (4000, 100)); ci = lambda z: [float(q) for q in np.percentile(z, [2.5, 97.5])]   # noqa: E731
    res["all 100: rule, 10 feet against owner"] = {"agree": 100 * float((W == O).mean()), "agree_ci": ci(100 * (W == O).mean(1)[i].mean(1))}
    gain = 100 * ((W == O).mean(1) - (R == O).mean(1)); empty = 100. * ((R.sum(1) == 0) * 1 - (O.sum(1) == 0)); more = O & ~R
    res["10 feet, gain in agreement with the owner"] = [float(gain.mean()), *ci(gain[i].mean(1))]
    res["shots with nobody going, of 100"] = {"rule": int((R.sum(1) == 0).sum()), "owner": int((O.sum(1) == 0).sum()), "gap": [float(empty.mean()), *ci(empty[i].mean(1))]}
    res["shots with nobody going, whole study, percent"] = {f"{n} feet": 100 * float((study(near=n)[0].n == 0).mean()) for n in (8, 10)}
    res["owner only"] = {"all": int(more.sum()), "ended 8 to 10 feet out": int((more & (d1 <= 10)).sum()), "farther out, at least 2 feet closer": int((more & (d1 > 10) & (d0 - d1 >= 2)).sum())}
    print(json.dumps({k: res[k] for k in list(res)[-5:]}, indent=1))
    (HERE / "agreement.json").write_text(json.dumps(res, indent=1))
    print("\nrule and owner differ:")
    for i, j in zip(*np.where(M["rule"] != M["owner"])): print(f"shot {i + 1:3d} {L[j]}  {d0[i, j]:5.1f} -> {d1[i, j]:5.1f} ft  rule {int(M['rule'][i, j])} owner {int(M['owner'][i, j])} claude {int(M['claude'][i, j])}")
