"""Who pays? SLO-met by predicted-cost decile and by tiny_bert size; added tests; send lag.
Not part of the pre-registered rule. Usage: python3 -m src.analysis.e7_starve <E7 roots...>"""
import collections, glob, json, os, sys
import numpy as np, pandas as pd
from scipy import stats
from src.load.gen import interp

prof = json.load(open("results/e7/profile_frozen.json"))
rows, lag, runs = collections.defaultdict(lambda: [0, 0]), [], []
for root in sys.argv[1:]:
    for f in glob.glob(os.path.join(root, "f*", "*.json")):
        d = json.load(open(f))
        fl, lab, rep = d["wl"]["min_deadline_ms"], d["label"], d["rep"]
        wl = d["wl"]["process"] if d["wl"]["process"] != "replay" else f"replay{d['wl']['rate']:.0f}"
        cost = np.array([interp(prof, r[1], r[2]) for r in d["client"]])
        # deciles are defined on the offered trace, so they are identical across policies
        dec = np.minimum((np.argsort(np.argsort(cost, kind="stable")) * 10) // len(cost), 9)
        for r, k in zip(d["client"], dec):
            ok = r[7] == 200 and r[6] <= r[3]
            keys = [("decile", int(k))]
            if r[1] == "tiny_bert":
                keys.append(("bert", "8-32" if r[2] <= 32 else "33-80" if r[2] <= 80 else "81-128"))
            for kk in keys:
                a = rows[(fl, wl, lab, rep) + kk]; a[0] += ok; a[1] += 1
        lag.append(dict(wl=wl, floor=fl, label=lab, p99=float(np.percentile([r[8] for r in d["client"]], 99))))
out = pd.DataFrame([dict(floor=k[0], wl=k[1], label=k[2], rep=k[3], group=k[4], key=str(k[5]), met=v[0] / v[1], n=v[1])
                    for k, v in rows.items()])
dst = os.environ.get("CE_OUT", "results/e7")
out.groupby(["floor", "wl", "label", "group", "key"])[["met", "n"]].mean().to_csv(f"{dst}/starve.csv")
pd.DataFrame(lag).to_csv(f"{dst}/send_lag.csv", index=False)
L = pd.DataFrame(lag)
print("send-lag P99 ms: median %.1f, max %.1f, runs >10 ms: %d of %d" % (L.p99.median(), L.p99.max(), (L.p99 > 10).sum(), len(L)))
