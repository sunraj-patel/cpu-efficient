"""Experiment grids. Resumable: skips runs whose raw file exists.
Usage: python -m src.exp.suite E1|E2|E3|E4 [--reps N]
"""
import argparse
import glob
import os
import sys

import json
import time

import numpy as np
import psutil

from src.exp.run import run_one

QC_MAX = 1.6    # a run is invalid if median single-thread service time of heavy models > 1.6x offline profile
PROF = None


def wait_quiet(limit=20.0, max_wait=3600):
    """Block until the machine is idle (another job would contaminate timings)."""
    t0 = time.time()
    while time.time() - t0 < max_wait:
        if psutil.cpu_percent(interval=3) < limit:
            return True
        time.sleep(10)
    return False


def qc_ratio(path):
    global PROF
    PROF = PROF or json.load(open("models/profile.json"))
    d = json.load(open(path))
    r = []
    for x in d["server"]["records"]:
        if x[4] == "ok" and x[9] == 1 and x[10] == 1 and x[1] in ("cnn", "tiny_bert", "mlp") and x[8] > 0:
            t = PROF[x[1]]["1"]
            xs = sorted(map(int, t))
            r.append(x[8] / float(np.interp(x[2], xs, [t[str(k)] for k in xs])))
    return float(np.median(r)) if len(r) >= 20 else 1.0

HEAVY = {"logreg_tab": 1, "lgbm_tab": 1, "xgb_tab": 1, "rf_pipe": 1, "mlp": 1, "cnn": 4, "tiny_bert": 4}
DUR = 12.0

# (label tag, preset, limit, overrides)
BASELINES = [("sync", "sync", 0, {}), ("fixed8", "fixed", 8, {}), ("fixed16", "fixed", 16, {}),
             ("fixed32", "fixed", 32, {}), ("batch", "batch", 32, {}), ("rr", "rr", 0, {}),
             ("ll", "ll", 0, {}), ("slo", "slo", 0, {})]
ABLATE = [("slo", "slo", 0, {}), ("slo_nopred", "slo_nopred", 0, {}), ("slo_fifo", "slo_fifo", 0, {}),
          ("slo_nothreads", "slo_nothreads", 0, {}), ("slo_noadm", "slo_noadm", 0, {}),
          ("slo_noadapt", "slo_noadapt", 0, {}), ("slo_oracle", "slo_oracle", 0, {}),
          ("slo_noise0.5", "slo", 0, {"pred_noise": 0.5}), ("slo_noise1.0", "slo", 0, {"pred_noise": 1.0}),
          ("fixed16", "fixed", 16, {})]


COLAB = os.environ.get("CE_COLAB") == "1"   # small-machine mode: 1 worker core, rates x0.5


E7 = [("edf_predexp", "edf_predexp", 0), ("sjf_predexp", "sjf_predexp", 0), ("fifo_predexp", "fifo_predexp", 0),
      ("slo", "slo", 0), ("fixed6", "fixed", 6), ("fixed8", "fixed", 8), ("edf_drop", "edf_drop", 0), ("sync", "sync", 0)]

E8 = [("edf_predexp", "edf_predexp", 0), ("sjf_predexp", "sjf_predexp", 0), ("slo", "slo", 0),
      ("fixed6", "fixed", 6), ("fixed8", "fixed", 8), ("sync", "sync", 0),
      ("ray_q4", "ray", 4), ("ray_q8", "ray", 8), ("ray_q16", "ray", 16)]


def jobs(exp, reps):
    out = _jobs(exp, reps)
    sc = float(os.environ.get("CE_RATE_SCALE", "1"))
    if sc != 1.0:   # rescale offered load to this machine's capacity (set from profile ratio)
        out = [(e, l, p, c, lim, o, dict(w, rate=round(w["rate"] * sc, 1)), r) for (e, l, p, c, lim, o, w, r) in out]
    if COLAB:
        if exp == "E4":
            return []   # core-count sensitivity needs more cores than a 2-vCPU VM has
        out = [(e, l, p, 1, lim, o, dict(w, rate=w["rate"] * 0.5), r) for (e, l, p, c, lim, o, w, r) in out]
    return out


def _jobs(exp, reps):
    out = []
    if exp == "E1":      # throughput vs latency / load sweep, Poisson
        for rate in (400, 600, 800, 1000, 1300):
            for lab, pol, lim, over in BASELINES:
                for rep in range(reps):
                    out.append((exp, lab, pol, 2, lim, over,
                                dict(duration=DUR, rate=rate, mix=HEAVY, process="poisson", seed=11), rep))
    elif exp == "E2":    # burstiness at fixed mean rate
        for burst in (1, 2, 4, 8):
            for lab, pol, lim, over in BASELINES:
                for rep in range(reps):
                    out.append((exp, lab, pol, 2, lim, over,
                                dict(duration=DUR, rate=700, mix=HEAVY, process="mmpp", burst=burst, seed=22), rep))
    elif exp == "E3":    # ablations under bursty heavy load
        for lab, pol, lim, over in ABLATE:
            for rep in range(reps):
                out.append((exp, lab, pol, 2, lim, over,
                            dict(duration=DUR, rate=800, mix=HEAVY, process="mmpp", burst=4, seed=33), rep))
    elif exp == "E4":    # core-count sensitivity, rate scaled to ~0.9x capacity per core
        for cores, rate in ((2, 800), (3, 1250), (4, 1700)):
            for lab, pol, lim, over in BASELINES:
                if lab in ("fixed8", "rr", "ll"):
                    continue
                for rep in range(reps):
                    out.append((exp, lab, pol, cores, lim, over,
                                dict(duration=DUR, rate=rate, mix=HEAVY, process="mmpp", burst=4, seed=44), rep))
    elif exp == "E6":    # review-driven: deadline-drop baselines + finer fixed-limit grid, same session
        E6 = [("slo", "slo", 0, {}), ("fixed8", "fixed", 8, {}), ("fixed2", "fixed", 2, {}),
              ("fixed3", "fixed", 3, {}), ("fixed4", "fixed", 4, {}), ("fixed6", "fixed", 6, {}),
              ("fifo_drop", "fifo_drop", 0, {}), ("fixed8_drop", "fixed_drop", 8, {}),
              ("edf_drop", "edf_drop", 0, {}), ("edf_predexp", "edf_predexp", 0, {})]
        for lab, pol, lim, over in E6:
            for rate, burst, proc in ((1000, 1, "poisson"), (700, 4, "mmpp")):
                for rep in range(reps):
                    out.append((exp, lab, pol, 2, lim, over,
                                dict(duration=DUR, rate=rate, mix=HEAVY, process=proc, burst=burst, seed=66), rep))
    elif exp == "E7":    # docs/04-protocol-e7.md: queue order x deadline floor, unused seeds
        only = os.environ.get("CE_WL")   # poisson | mmpp: split the grid over two jobs
        for floor in (4, 8, 16, 32):
            for rate, burst, proc, seed in ((1000, 1, "poisson", 101), (700, 4, "mmpp", 102)):
                if only and proc != only:
                    continue
                for lab, pol, lim in E7:
                    for rep in range(reps):
                        out.append((exp, lab, pol, 2, lim, {},
                                    dict(duration=DUR, rate=rate, mix=HEAVY, process=proc, burst=burst, seed=seed,
                                         min_deadline_ms=floor, count_tol=0.03), rep))
    elif exp == "E8":    # docs/05-protocol-e8.md: real arrival times; stock Ray Serve as external baseline
        for floor in (8, 32):
            for rate in (400, 700, 1000):
                for lab, pol, lim in E8:
                    for rep in range(reps):
                        out.append((exp, lab, pol, 2, lim, {},
                                    dict(duration=DUR, rate=rate, mix=HEAVY, process="replay", seed=201,
                                         min_deadline_ms=floor), rep))
    elif exp == "E9":    # docs/06-protocol-e9-e10.md: E8 Ray rerun with default proxy, plus anchors
        for floor in (8, 32):
            for rate in (100, 400, 700, 1000):
                for lab, pol, lim in [e for e in E8 if e[1] == "ray" or e[0] in ("sjf_predexp", "fixed8")]:
                    for rep in range(reps):
                        out.append((exp, lab, pol, 2, lim, {},
                                    dict(duration=DUR, rate=rate, mix=HEAVY, process="replay", seed=201,
                                         min_deadline_ms=floor), rep))
    elif exp == "E10":   # which parts of shortest-job-first matter
        for rate, burst, proc, seed in ((1000, 1, "poisson", 101), (700, 4, "mmpp", 102)):
            for lab in ("sjf_predexp", "sjf_noexp", "sjf_model"):
                for rep in range(reps):
                    out.append((exp, lab, lab, 2, 0, {},
                                dict(duration=DUR, rate=rate, mix=HEAVY, process=proc, burst=burst, seed=seed,
                                     min_deadline_ms=8, count_tol=0.03), rep))
    elif exp == "E5":    # confirmatory (pre-specified): slo vs best static limit, fresh seeds, n=10
        keep = ("sync", "fixed8", "fixed16", "slo")
        for lab, pol, lim, over in BASELINES:
            if lab not in keep:
                continue
            for rate, burst, proc in ((1000, 1, "poisson"), (700, 4, "mmpp")):
                for rep in range(reps):
                    out.append((exp, lab, pol, 2, lim, over,
                                dict(duration=DUR, rate=rate, mix=HEAVY, process=proc, burst=burst, seed=55), rep))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("exp")
    ap.add_argument("--reps", type=int, default=4)
    a = ap.parse_args()
    js = jobs(a.exp, a.reps)
    # interleave repetitions so drift (thermal etc.) is spread across policies
    js.sort(key=lambda j: (j[7], j[6]["rate"], j[6].get("burst", 1), j[6].get("min_deadline_ms", 0), j[1]))
    for i, (exp, lab, pol, cores, lim, over, wl, rep) in enumerate(js):
        outdir = f"results/raw/{exp}"
        if "min_deadline_ms" in wl:
            outdir += f"/f{wl['min_deadline_ms']:g}"
        pat = f"{outdir}/{lab}_{pol}_L{lim}_r{wl['rate']:g}_b{wl.get('burst', 1):g}_c{cores}_rep{rep}.json"
        if os.path.exists(pat):
            continue
        print(f"[{i + 1}/{len(js)}] {exp} {lab} rate={wl['rate']} burst={wl.get('burst', 1)} cores={cores} rep={rep}",
              flush=True)
        for attempt in range(4):
            wait_quiet()
            try:
                path = run_one(pol, cores, lim, over, wl, rep, outdir, tag=f"{lab}_")
            except Exception as e:  # keep the suite going; record the failure
                print("FAILED", e, flush=True)
                break
            q = qc_ratio(path)
            if q <= QC_MAX:
                break
            print(f"  QC fail (service-time ratio {q:.2f}); retry {attempt + 1}", flush=True)
            os.makedirs(outdir + "_contaminated", exist_ok=True)
            os.replace(path, os.path.join(outdir + "_contaminated", os.path.basename(path)))


if __name__ == "__main__":
    main()
