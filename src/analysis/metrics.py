"""Compute per-run metrics from raw logs. Client-side latency is the ground truth.

A request is *good* if HTTP 200 and client latency <= its deadline. Rejected (429) and
expired (504) requests count as SLO failures for goodput but are reported separately,
so admission control cannot hide failures.
"""
import json
import sys

import numpy as np


def summarize(path_or_obj):
    d = json.load(open(path_or_obj)) if isinstance(path_or_obj, str) else path_or_obj
    c = np.array([r[1:] for r in d["client"]], dtype=object)
    lat = np.array([r[6] for r in d["client"]], dtype=float)
    dl = np.array([r[3] for r in d["client"]], dtype=float)
    code = np.array([r[7] for r in d["client"]], dtype=int)
    n = len(lat)
    dur = d["wl"]["duration"]
    ok = code == 200
    good = ok & (lat <= dl)
    late = ok & (lat > dl)
    rej = code == 429
    exp = code == 504
    to = code <= 0
    lat_ok = lat[ok]
    out = dict(policy=d["policy"], rep=d["rep"], rate=d["wl"]["rate"], n=n,
               offered_rps=n / dur, goodput_rps=good.sum() / dur, success_rps=ok.sum() / dur,
               good_frac=good.mean(), late_frac=late.mean(), reject_frac=rej.mean(),
               expired_frac=exp.mean(), timeout_frac=to.mean(),
               miss_frac_of_admitted=(late.sum() + to.sum()) / max(1, (ok | to).sum()))
    if len(lat_ok):
        for q in (50, 90, 95, 99):
            out[f"p{q}_ms"] = float(np.percentile(lat_ok, q))
        out["mean_ms"] = float(lat_ok.mean())
    # server-side resource usage during measurement window
    res = d["server"].get("resources", [])
    if len(res) >= 2:
        cpu0, cpu1 = res[0][2], res[-1][2]
        out["cpu_s_per_req"] = (cpu1 - cpu0) / max(1, ok.sum())
        out["req_per_cpu_s"] = ok.sum() / max(1e-9, cpu1 - cpu0)
        out["sys_cpu_pct_mean"] = float(np.mean([r[1] for r in res]))
        out["rss_mb_peak"] = max(r[3] for r in res) / 2**20
        out["rss_mb_mean"] = float(np.mean([r[3] for r in res])) / 2**20
        out["procs"] = res[-1][4]
        out["threads_peak"] = max(r[5] for r in res)
    smp = d["server"].get("samples", [])
    if smp:
        out["queue_peak"] = max(s[1] for s in smp)
        out["queue_mean"] = float(np.mean([s[1] for s in smp]))
    oh = d["server"].get("overhead_n", 0)
    if oh:
        out["ctrl_us_per_req"] = d["server"]["overhead_ns"] / oh / 1e3
    out["client_lag_p99_ms"] = float(np.percentile([r[8] for r in d["client"]], 99))
    return out


if __name__ == "__main__":
    for p in sys.argv[1:]:
        s = summarize(p)
        print(json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in s.items()}, indent=1))
