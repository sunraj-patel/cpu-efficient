"""Offline service-time profile: median seconds per (model, threads, size). Used for
(a) deadline assignment in the workload generator and (b) the oracle-predictor ablation.
Run: python -m src.zoo.profile [--threads 1,2,4]  -> models/profile.json
"""
import argparse
import json
import statistics
import time

import numpy as np

from src.zoo.runtime import ZooModel


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--threads", default="1,2,4")
    ap.add_argument("--reps", type=int, default=15)
    a = ap.parse_args()
    man = json.load(open("models/manifest.json"))
    man = {m["name"]: m for m in man["models"]}
    prof = {}
    rng = np.random.default_rng(0)
    for name, m in man.items():
        prof[name] = {}
        lo, hi = m["size_min"], m["size_max"]
        grid = sorted({lo, hi, *np.linspace(lo, hi, 6).astype(int).tolist()})
        for t in map(int, a.threads.split(",")):
            z = ZooModel(name, intra_threads=t)
            for _ in range(5):
                z.run(grid[0], rng)
            tab = {}
            for s in grid:
                xs = []
                for _ in range(a.reps):
                    t0 = time.perf_counter()
                    z.run(s, rng)
                    xs.append(time.perf_counter() - t0)
                tab[str(s)] = statistics.median(xs)
            prof[name][str(t)] = tab
            print(name, t, {k: round(v * 1e3, 2) for k, v in tab.items()}, flush=True)
    json.dump(prof, open("models/profile.json", "w"), indent=1)


if __name__ == "__main__":
    main()
