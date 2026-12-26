"""E7 analysis, as fixed in docs/04-protocol-e7.md.
Usage: python -m src.analysis.e7 <dir containing f4/ f8/ f16/ f32/ raw runs> [more dirs]"""
import collections
import glob
import json
import os
import sys

import numpy as np


def run_metrics(d):
    floor = d["wl"]["min_deadline_ms"]
    n, good = collections.Counter(), collections.Counter()
    lat = []
    for r in d["client"]:   # [id, model, size, deadline_ms, t_sched, lag, latency_ms, status, ...]
        ok = r[7] == 200 and r[6] <= r[3]
        for k in ("all", r[1], "at_floor" if r[3] <= floor + 1e-4 else "above_floor"):
            n[k] += 1
            good[k] += ok
        if r[7] == 200:
            lat.append(r[6])
    m = {k: good[k] / n[k] for k in n}
    m["macro"] = float(np.mean([m[k] for k in n if k not in ("all", "at_floor", "above_floor")]))
    m["p99_ms"] = float(np.percentile(lat, 99)) if lat else np.nan
    m["n"] = n["all"]
    return m


def holm(ps):
    order = np.argsort(ps)
    out, running = np.empty(len(ps)), 0.0
    for i, j in enumerate(order):
        running = max(running, min(1.0, (len(ps) - i) * ps[j]))
        out[j] = running
    return out


def main():
    import pandas as pd            # only needed for analysis, not on compute nodes
    from scipy import stats

    rows = []
    for root in sys.argv[1:]:
        for f in glob.glob(os.path.join(root, "f*", "*.json")):
            d = json.load(open(f))
            rows.append(dict(label=d["label"], floor=d["wl"]["min_deadline_ms"], wl=(d["wl"]["process"] if d["wl"]["process"] != "replay"
                                 else f"replay{d['wl']['rate']:.0f}"),
                             rep=d["rep"], **run_metrics(d)))
    df = pd.DataFrame(rows)
    out = os.environ.get("CE_OUT", "results/e7")
    os.makedirs(out, exist_ok=True)
    df.to_csv(f"{out}/runs.csv", index=False)
    mean = df.drop(columns="rep").groupby(["floor", "wl", "label"]).mean()
    mean.to_csv(f"{out}/means.csv")
    print(mean[["all", "macro", "at_floor", "above_floor", "p99_ms"]].round(3).to_string())
    print(df.groupby(["floor", "wl", "label"]).size().value_counts().rename("cells by repetition count"))

    def series(floor, wl, lab, metric):
        s = df[(df.floor == floor) & (df.wl == wl) & (df.label == lab)]
        return s.set_index("rep")[metric].sort_index()

    tests = []
    for floor in sorted(df.floor.unique()):
        for wl in sorted(df.wl.unique()):
            for metric in ("all", "macro"):
                base = max(("fixed6", "fixed8"), key=lambda l: series(floor, wl, l, metric).mean())
                for other in (base, "sjf_predexp"):
                    a, b = series(floor, wl, "edf_predexp", metric), series(floor, wl, other, metric)
                    a, b = a.align(b, join="inner")
                    tests.append(dict(floor=floor, wl=wl, metric=metric, vs=other, n=len(a),
                                      diff=(a - b).mean(), wins=int((a > b).sum()),
                                      p=stats.wilcoxon(a, b).pvalue if (a != b).any() else 1.0))
    t = pd.DataFrame(tests)
    primary = (t.floor == 8) & (t.vs != "sjf_predexp")
    t.loc[primary, "p_holm"] = holm(t[primary].p.to_numpy())
    t.to_csv(f"{out}/tests.csv", index=False)
    print(t.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
