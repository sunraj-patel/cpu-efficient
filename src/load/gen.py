"""Reproducible workload generation (deterministic from a seed) and an open-loop client.

Trace = list of (t_arrive_s, model, size, deadline_ms). Synthetic arrival processes:
  poisson : exponential inter-arrivals at `rate`
  mmpp    : 2-state Markov-modulated Poisson; mean rate = `rate`; `burst` = high/low rate ratio
            (burst=1 reduces to Poisson). Mean sojourn `sojourn_s` in each state.
Deadlines: mult * single-thread service time at that size (from profile), with a `tight_frac`
fraction of requests getting `tight_mult` instead (two SLO classes).
"""
import asyncio
import json
import math
import random
import time

import aiohttp
import numpy as np


REPLAY_CSV = "data/AzureLLMInferenceTrace_conv.csv"   # public Azure LLM inference trace (2023)


def replay_times(n, window, duration_s, path=REPLAY_CSV):
    """n consecutive real arrivals, window 0..9 spread over the trace, time-compressed into duration_s.
    Only timestamps are used; models, sizes and deadlines stay synthetic."""
    import datetime as dt
    with open(path) as f:
        next(f)
        ts = [dt.datetime.fromisoformat(l.split(",", 1)[0][:26]).timestamp() for l in f]
    if n + 1 > len(ts):
        raise ValueError(f"trace has {len(ts)} arrivals, need {n + 1}")
    off = window * (len(ts) - n - 1) // 9
    span = ts[off + n] - ts[off]
    return [(x - ts[off]) * duration_s / span for x in ts[off:off + n]]


def _size(model, manifest, rng):
    m = manifest[model]
    lo, hi = m["size_min"], m["size_max"]
    # lognormal body, clipped: most requests small, a heavy tail of large inputs
    mu = math.log(max(lo, 1) + (hi - lo) * 0.15)
    v = int(round(rng.lognormvariate(mu, 0.8)))
    return max(lo, min(hi, v))


def interp(profile, model, size, t=1):
    tab = profile[model][str(t)]
    xs = sorted(int(k) for k in tab)
    return float(np.interp(size, xs, [tab[str(x)] for x in xs]))


def make_trace(duration_s, rate, mix, manifest, profile, seed=0, process="poisson", burst=1.0,
               sojourn_s=2.0, mult=12.0, tight_mult=6.0, tight_frac=0.3, min_deadline_ms=8.0, count_tol=None):
    """count_tol: redraw (deterministically) until the request count is within this fraction of
    rate*duration, with a random initial MMPP state. None keeps the E1-E6 traces unchanged."""
    rng = random.Random(seed)
    names = list(mix)
    w = [mix[n] for n in names]
    if process == "replay":   # seed = 1000*base + repetition
        out = []
        for t in replay_times(int(rate * duration_s), seed % 1000, duration_s):
            m = rng.choices(names, w)[0]
            s = _size(m, manifest, rng)
            k = tight_mult if rng.random() < tight_frac else mult
            out.append((t, m, s, max(min_deadline_ms, k * interp(profile, m, s) * 1e3)))
        return out
    # state rates so the long-run mean equals `rate`
    if process == "mmpp" and burst > 1:
        lo = 2 * rate / (1 + burst)
        hi = burst * lo
        rates = [lo, hi]
    else:
        rates = [rate, rate]
    for _ in range(1000):
        out = _draw(rng, rates, duration_s, names, w, manifest, profile, sojourn_s, mult, tight_mult,
                    tight_frac, min_deadline_ms, random_start=count_tol is not None)
        if count_tol is None or abs(len(out) / (rate * duration_s) - 1) <= count_tol:
            return out
    raise RuntimeError("no trace within count_tol")


def _draw(rng, rates, duration_s, names, w, manifest, profile, sojourn_s, mult, tight_mult, tight_frac,
          min_deadline_ms, random_start):
    state = rng.randrange(2) if random_start else 0
    t, until = 0.0, rng.expovariate(1 / sojourn_s)
    out = []
    while True:
        r = rates[state]
        t += rng.expovariate(r)
        while t > until:
            # state switch happens at `until`; resample the residual under the new rate
            state ^= 1
            t = until + rng.expovariate(rates[state])
            until += rng.expovariate(1 / sojourn_s)
        if t >= duration_s:
            break
        m = rng.choices(names, w)[0]
        s = _size(m, manifest, rng)
        k = tight_mult if rng.random() < tight_frac else mult
        dl = max(min_deadline_ms, k * interp(profile, m, s) * 1e3)
        out.append((t, m, s, dl))
    return out


async def run_trace(url, trace, timeout_s=10.0, conc_limit=4000, t0=None, ids=None):
    conn = aiohttp.TCPConnector(limit=conc_limit, force_close=False)
    ids = list(range(len(trace))) if ids is None else ids
    res = [None] * len(trace)
    async with aiohttp.ClientSession(connector=conn, timeout=aiohttp.ClientTimeout(total=timeout_s)) as ses:
        t0 = time.perf_counter() if t0 is None else t0

        async def one(k, item):
            i = ids[k]
            ta, m, s, dl = item
            delay = t0 + ta - time.perf_counter()
            if delay > 0:
                await asyncio.sleep(delay)
            ts = time.perf_counter()
            try:
                async with ses.post(url + "/infer", json={"model": m, "size": s, "deadline_ms": dl,
                                                          "seed": i}) as r:
                    await r.read()
                    code = r.status
            except asyncio.TimeoutError:
                code = 0
            except aiohttp.ClientError:
                code = -1
            te = time.perf_counter()
            res[k] = (i, m, s, dl, ta, ts - t0, (te - ts) * 1e3, code, (ts - (t0 + ta)) * 1e3)

        await asyncio.gather(*[one(k, it) for k, it in enumerate(trace)])
    return res  # (id, model, size, deadline_ms, sched_t, send_t, latency_ms, code, send_lag_ms)


def _shard(args):
    url, trace, ids, t0, timeout_s = args
    return asyncio.run(run_trace(url, trace, timeout_s=timeout_s, t0=t0, ids=ids))


def run_trace_mp(url, trace, nproc=1, timeout_s=10.0):
    """Open-loop client split over `nproc` processes (round-robin shards, shared start time, original request ids).
    Result is identical in format and order to run_trace; used when one Python event loop cannot keep send lag low."""
    if nproc <= 1:
        return asyncio.run(run_trace(url, trace, timeout_s=timeout_s))
    import multiprocessing as mp
    t0 = time.perf_counter() + 0.5   # CLOCK_MONOTONIC is system-wide, so the value is valid in the children
    jobs = [(url, trace[k::nproc], list(range(k, len(trace), nproc)), t0, timeout_s) for k in range(nproc)]
    with mp.get_context("fork").Pool(nproc) as pool:
        parts = pool.map(_shard, jobs, chunksize=1)
    res = [None] * len(trace)
    for part in parts:
        for r in part:
            res[r[0]] = r
    return res
