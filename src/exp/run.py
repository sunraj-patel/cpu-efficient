"""Run one (policy, workload, repetition): start server, warm up, replay trace, save raw logs."""
import argparse
import shutil
import asyncio
import json
import os
import platform
import signal
import subprocess
import sys
import time
import urllib.request

import aiohttp

from src.load.gen import make_trace, run_trace, run_trace_mp

PY = sys.executable
MODELS = "logreg_tab,lgbm_tab,xgb_tab,rf_pipe,mlp,cnn,tiny_bert"


def wait_ready(port, timeout=120):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/metrics", timeout=1).read()
            return
        except Exception:
            time.sleep(0.3)
    raise RuntimeError("server did not start")


def http(port, path, method="GET"):
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", method=method, data=b"" if method == "POST" else None)
    return json.loads(urllib.request.urlopen(req, timeout=60).read())


def _cpuset(spec):
    out = set()
    for part in spec.split(","):
        a, _, b = part.partition("-")
        out |= set(range(int(a), int(b or a) + 1))
    return out


def _cpu_model():
    try:
        for l in open("/proc/cpuinfo"):
            if l.startswith("model name"):
                return l.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor()


def _power():
    try:
        return subprocess.run(['pmset', '-g', 'batt'], capture_output=True, text=True).stdout.splitlines()[0]
    except Exception:
        return 'unknown'


def run_one(policy, cores, limit, over, wl, rep, outdir, port=8080, warm_s=6.0, tag=""):
    """wl: dict(duration, rate, mix, process, burst, mult, tight_mult, tight_frac, seed)"""
    man = json.load(open("models/manifest.json"))
    man = {m["name"]: m for m in man["models"]}
    prof = json.load(open("models/profile.json"))
    seed = wl.get("seed", 0) * 1000 + rep
    kw = {k: v for k, v in wl.items() if k not in ("duration", "rate", "mix", "seed")}
    trace = make_trace(wl["duration"], wl["rate"], wl["mix"], man, prof, seed=seed, **kw)
    warm = make_trace(warm_s, min(wl["rate"], 150), wl["mix"], man, prof, seed=seed + 7, process="poisson")
    cmd = [PY, "-m", "src.serve.server", "--policy", policy, "--cores", str(cores), "--limit", str(limit),
           "--port", str(port), "--models", MODELS, "--profile", "models/profile.json",
           "--over", json.dumps(over)]
    py = PY
    if policy == "ray":   # external baseline runs from its own environment
        py = os.environ.get("CE_RAY_PY", PY)
        cmd = [py, "-m", "src.serve.ray_server", "--cores", str(cores), "--limit", str(limit),
               "--port", str(port), "--models", MODELS]
    if os.environ.get("CE_SERVER_CPUS") and shutil.which("taskset"):   # Linux isolation: server tree on its own cores
        cmd = ["taskset", "-c", os.environ["CE_SERVER_CPUS"]] + cmd
    if os.environ.get("CE_CLIENT_CPUS") and hasattr(os, "sched_setaffinity"):
        os.sched_setaffinity(0, _cpuset(os.environ["CE_CLIENT_CPUS"]))
    log = open(f"server_{policy}.log", "w")   # a file, not a pipe: a chatty server must not block
    srv = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=log)
    try:
        wait_ready(port)
        if policy == "ray":
            time.sleep(3.0)   # let every replica finish loading
        url = f"http://127.0.0.1:{port}"
        asyncio.run(run_trace(url, warm))
        time.sleep(1.0)
        http(port, "/reset", "POST")
        t_start = time.perf_counter()
        res = run_trace_mp(url, trace, int(os.environ.get("CE_CLIENT_PROCS", "1")))
        t_end = time.perf_counter()
        time.sleep(0.5)
        dump = http(port, "/dump")
    finally:
        srv.send_signal(signal.SIGINT)
        try:
            srv.wait(40 if policy == "ray" else 10)
        except subprocess.TimeoutExpired:
            srv.kill()
    os.makedirs(outdir, exist_ok=True)
    name = f"{tag}{policy}_L{limit}_r{wl['rate']:g}_b{wl.get('burst', 1):g}_c{cores}_rep{rep}.json"
    out = dict(label=tag.rstrip('_'), power=_power(), policy=policy, cores=cores, limit=limit, over=over, wl=wl, rep=rep,
               client=res, server=dump, wall=(t_end - t_start),
               env=dict(cpu=_cpu_model(), pinned=os.environ.get('CE_SERVER_CPUS', ''), platform=platform.platform(), machine=platform.machine(),
                        python=platform.python_version()))
    json.dump(out, open(os.path.join(outdir, name), "w"))
    return os.path.join(outdir, name)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--policy", default="sync")
    ap.add_argument("--cores", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--rate", type=float, default=100)
    ap.add_argument("--duration", type=float, default=15)
    ap.add_argument("--burst", type=float, default=1.0)
    ap.add_argument("--out", default="results/raw/smoke")
    a = ap.parse_args()
    mix = {m: 1 for m in MODELS.split(",")}
    wl = dict(duration=a.duration, rate=a.rate, mix=mix, process="mmpp" if a.burst > 1 else "poisson",
              burst=a.burst, seed=1)
    print(run_one(a.policy, a.cores, a.limit, {}, wl, 0, a.out))
