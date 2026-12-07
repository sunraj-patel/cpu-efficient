"""Rate scale for a new machine: ratio of mean per-request single-thread service time (heavy mix,
mid-range sizes) on the reference machine (models/profile_mac.json) to this machine (models/profile.json).
Prints the factor to multiply offered rates by so utilisation matches the reference runs."""
import json
import sys

import numpy as np

MIX = {"logreg_tab": 1, "lgbm_tab": 1, "xgb_tab": 1, "rf_pipe": 1, "mlp": 1, "cnn": 4, "tiny_bert": 4}


def mean_cost(p):
    tot = w = 0.0
    for m, wt in MIX.items():
        t = p[m]["1"]
        xs = sorted(map(int, t))
        tot += wt * float(np.mean([t[str(x)] for x in xs]))
        w += wt
    return tot / w


ref = json.load(open("models/profile_mac.json"))
me = json.load(open("models/profile.json"))
r = mean_cost(ref) / mean_cost(me)
print(f"{min(max(r, 0.3), 1.5):.3f}", file=sys.stdout)
print(f"raw ratio {r:.3f}", file=sys.stderr)
