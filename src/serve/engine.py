"""Scheduling engine: one event loop, C worker processes, C core tokens.

All baselines and the proposed mechanism (and its ablations) are configurations of this
engine so they share identical workers, models, HTTP layer and instrumentation.
"""
import asyncio
import collections
import heapq
import itertools
import json
import math
import multiprocessing as mp
import random
import time
from dataclasses import dataclass, field, asdict

import numpy as np

from src.serve.worker import worker_main

MAX_ROWS = 64   # largest row count the exported tabular models accept
BATCHABLE = {"logreg_tab", "lgbm_tab", "xgb_tab", "rf_pipe", "mlp", "cnn"}


@dataclass
class Cfg:
    name: str = "sync"
    cores: int = 4
    mode: str = "pull"          # pull (central queue) | push_rr | push_ll
    discipline: str = "fifo"    # fifo | edf | sjf (smallest predicted cost first)
    threads: tuple = (1,)       # intra-op thread options available to a job
    limit: int = 0              # max outstanding requests (queued+running); 0 = unlimited
    admission: bool = False     # predicted-feasibility admission control
    expire: bool = False        # drop queued requests that can no longer meet deadline
    expire_mode: str = "pred"   # pred: predicted-infeasible | drop: deadline already passed (no predictor)
    adapt: bool = False         # AIMD safety factor on predicted completion
    predictor: str = "online"   # online | oracle | none
    thread_budget: bool = False # choose threads per job from free core tokens
    batch: int = 1
    batch_wait_ms: float = 2.0
    pred_noise: float = 0.0     # lognormal sigma multiplied onto predictions (observability ablation)
    alpha0: float = 1.2
    beta: float = 0.15     # AIMD: increase factor when window miss rate > eps
    gamma: float = 0.03    # decrease factor otherwise
    eps: float = 0.03      # target admitted-miss fraction per window
    win: int = 100         # completions per control window

    def to_json(self):
        return asdict(self)


def preset(name, cores, limit=0, **over):
    base = dict(name=name, cores=cores)
    p = {
        "sync": dict(),
        "fixed": dict(limit=limit),
        "batch": dict(limit=limit, batch=8),
        "rr": dict(mode="push_rr"),
        "ll": dict(mode="push_ll"),
        "slo": dict(discipline="edf", admission=True, expire=True, adapt=True,
                    thread_budget=True, threads=(1, 2, 4)),
        # E6: deadline-aware baselines that need no cost model
        "fifo_drop": dict(expire=True, expire_mode="drop"),
        "fixed_drop": dict(limit=limit, expire=True, expire_mode="drop"),
        "edf_drop": dict(discipline="edf", expire=True, expire_mode="drop"),
        "edf_predexp": dict(discipline="edf", expire=True),
        # E7: same expiry rule, different queue order
        "sjf_predexp": dict(discipline="sjf", expire=True),
        "fifo_predexp": dict(discipline="fifo", expire=True),
        # E10: parts of shortest-job-first
        "sjf_noexp": dict(discipline="sjf"),
        "sjf_model": dict(discipline="sjf", expire=True, predictor="model"),   # per-model mean, ignores size
        # ablations of the proposed mechanism
        "slo_nopred": dict(predictor="none", discipline="edf", admission=True, expire=True,
                           adapt=True, thread_budget=True, threads=(1, 2, 4)),
        "slo_fifo": dict(discipline="fifo", admission=True, expire=True, adapt=True,
                         thread_budget=True, threads=(1, 2, 4)),
        "slo_nothreads": dict(discipline="edf", admission=True, expire=True, adapt=True),
        "slo_noadm": dict(discipline="edf", expire=True, adapt=True,
                          thread_budget=True, threads=(1, 2, 4)),
        "slo_noadapt": dict(discipline="edf", admission=True, expire=True,
                            thread_budget=True, threads=(1, 2, 4)),
        "slo_oracle": dict(predictor="oracle", discipline="edf", admission=True, expire=True,
                           adapt=True, thread_budget=True, threads=(1, 2, 4)),
    }[name.split("+")[0]]
    base.update(p)
    base.update(over)
    return Cfg(**base)


class RLS:
    """Exponentially-weighted least squares y = a + b*size from decayed sufficient statistics.
    Closed-form solve each update (stable when sizes cluster, unlike covariance-form RLS).
    Residual variance is an EW average of squared one-step-ahead errors."""

    def __init__(self, decay=0.995):
        self.d = decay
        self.sw = self.sx = self.sy = self.sxx = self.sxy = 0.0
        self.n = 0
        self.var = 0.0
        self.a = 0.0
        self.b = 0.0

    def predict(self, size):
        return self.a + self.b * size

    def update(self, size, y):
        if self.n:
            e = y - self.predict(size)
            self.var = 0.98 * self.var + 0.02 * e * e if self.n > 5 else e * e
        d = self.d
        self.sw = d * self.sw + 1
        self.sx = d * self.sx + size
        self.sy = d * self.sy + y
        self.sxx = d * self.sxx + size * size
        self.sxy = d * self.sxy + size * y
        self.n += 1
        mx, my = self.sx / self.sw, self.sy / self.sw
        vx = self.sxx / self.sw - mx * mx
        if vx > 1e-6 * max(1.0, mx * mx) and self.n >= 8:
            self.b = max(0.0, (self.sxy / self.sw - mx * my) / vx)
            self.a = my - self.b * mx
        else:
            self.b = 0.0
            self.a = my


class Predictor:
    def __init__(self, kind, profile=None, noise=0.0, seed=0):
        self.kind = kind
        self.m = {}
        self.sum_all = 0.0
        self.n_all = 0
        self.profile = profile or {}
        self.noise = noise
        self.rng = random.Random(seed)

    def observe(self, model, size, t, y):
        self.m.setdefault((model, t), RLS()).update(size, y)
        self.sum_all += y
        self.n_all += 1

    def known(self, model, t):
        r = self.m.get((model, t))
        return r is not None and r.n >= 3

    def _oracle(self, model, size, t):
        tab = self.profile.get(model, {}).get(str(t))
        if not tab:
            return None
        xs = sorted(int(k) for k in tab)
        ys = [tab[str(x)] for x in xs]
        return float(np.interp(size, xs, ys))

    def predict(self, model, size, t=1, p95=False):
        if self.kind == "none":
            v = self.sum_all / self.n_all if self.n_all else 0.005
            return v
        if self.kind == "model":
            r = self.m.get((model, t))
            if r is not None and r.n >= 3:
                return r.sy / r.sw
            return self.sum_all / self.n_all if self.n_all else 0.005
        if self.kind == "oracle":
            v = self._oracle(model, size, t)
            if v is not None:
                return v * (1.15 if p95 else 1.0)
        r = self.m.get((model, t))
        if r is not None and r.n >= 3:
            v = max(1e-4, r.predict(size))
            if p95:
                v += 1.64 * math.sqrt(r.var)
        else:
            r1 = self.m.get((model, 1))
            if r1 is not None and r1.n >= 3:
                v = max(1e-4, r1.predict(size)) / (t ** 0.7)
                if p95:
                    v += 1.64 * math.sqrt(r1.var)
            elif self.n_all:
                v = self.sum_all / self.n_all
            else:
                v = 0.005
        if self.noise:
            v *= math.exp(self.rng.gauss(0, self.noise))
        return v


@dataclass
class Req:
    id: int
    model: str
    size: int
    arrive: float
    deadline: float            # absolute (perf_counter)
    deadline_ms: float
    fut: asyncio.Future
    seed: int = 0
    pred: float = 0.0


@dataclass
class Job:
    id: int
    reqs: list
    model: str
    size: int
    t: int
    worker: int
    start: float
    pred: float


class Engine:
    def __init__(self, cfg: Cfg, models, profile=None):
        self.cfg = cfg
        self.models = models
        self.C = cfg.cores
        self.pred = Predictor(cfg.predictor, profile, cfg.pred_noise)
        self.alpha = cfg.alpha0
        self.win_n = 0
        self.win_miss = 0
        self.queue = collections.deque() if cfg.discipline == "fifo" else []   # heap unless FIFO
        self.wq = [collections.deque() for _ in range(self.C)]  # push modes
        self.tokens = self.C
        self.idle = []
        self.running = {}
        self.jobs = itertools.count()
        self.seq = itertools.count()
        self.conns = []
        self.procs = []
        self.outstanding = 0
        self.rr = 0
        self.records = []
        self.samples = []
        self.counts = collections.Counter()
        self.rng = random.Random(1)
        self.overhead_ns = 0   # controller time spent in admission+dispatch decisions
        self.overhead_n = 0
        self.timer = None

    # ---------------- lifecycle
    async def start(self):
        ctx = mp.get_context("spawn")
        loop = asyncio.get_running_loop()
        for i in range(self.C):
            a, b = ctx.Pipe()
            p = ctx.Process(target=worker_main, args=(b, self.models, tuple(self.cfg.threads)), daemon=True)
            p.start()
            self.conns.append(a)
            self.procs.append(p)
        for a in self.conns:
            await loop.run_in_executor(None, a.recv)  # ready
        self.idle = list(range(self.C))
        for i, a in enumerate(self.conns):
            loop.add_reader(a.fileno(), self._on_reply, i)

    def stop(self):
        for a in self.conns:
            try:
                a.send(None)
            except Exception:
                pass

    def reset(self):
        self.records.clear()
        self.samples.clear()
        self.counts.clear()
        self.overhead_ns = 0
        self.overhead_n = 0

    # ---------------- helpers
    def _qlen(self):
        if self.cfg.mode == "pull":
            return len(self.queue)
        return sum(len(q) for q in self.wq)

    def _queued(self):
        if self.cfg.mode == "pull":
            return [r for r in (self.queue if isinstance(self.queue, collections.deque) else [x[2] for x in self.queue])]
        return [r for q in self.wq for r in q]

    def est_work_ahead(self, now, deadline):
        """Core-seconds of work that will run before a new request with this deadline."""
        work = 0.0
        for j in self.running.values():
            rem = max(0.1 * j.pred, j.pred - (now - j.start))
            work += rem * j.t
        for r in self._queued():
            if self.cfg.discipline == "fifo" or r.deadline <= deadline:
                work += r.pred
        return work

    # ---------------- arrival
    def submit(self, req: Req):
        t0 = time.perf_counter_ns()
        cfg = self.cfg
        now = req.arrive
        req.pred = self.pred.predict(req.model, req.size, 1)          # mean: queued-work estimate
        own95 = self.pred.predict(req.model, req.size, 1, p95=True)   # tail: own completion estimate
        self.counts["arrived"] += 1
        if cfg.limit and self.outstanding >= cfg.limit:
            self._finish(req, "rejected_limit", now, now, 0, 1)
            return
        if cfg.admission and self._warm():
            wait = self.est_work_ahead(now, req.deadline) / self.C
            est = self.alpha * wait + own95
            if now + est > req.deadline:
                self._finish(req, "rejected_slo", now, now, 0, 1)
                self._acct(t0)
                return
        self.outstanding += 1
        if cfg.mode == "pull":
            if cfg.discipline != "fifo":
                key = req.deadline if cfg.discipline == "edf" else req.pred
                heapq.heappush(self.queue, (key, next(self.seq), req))
            else:
                self.queue.append(req)
        else:
            if cfg.mode == "push_rr":
                w = self.rr % self.C
                self.rr += 1
            else:  # least outstanding
                w = min(range(self.C), key=lambda i: len(self.wq[i]) + (0 if i in self.idle else 1))
            self.wq[w].append(req)
        self._dispatch()
        self._acct(t0)

    def _warm(self):
        return self.pred.n_all >= 5 or self.pred.kind == "oracle"

    def _acct(self, t0):
        self.overhead_ns += time.perf_counter_ns() - t0
        self.overhead_n += 1

    # ---------------- dispatch
    def _pick_threads(self, model, size, free, qlen):
        cfg = self.cfg
        if not cfg.thread_budget or len(cfg.threads) == 1:
            return 1
        spare = free - 1 - qlen
        if spare < 1:
            return 1
        base = self.pred.predict(model, size, 1)
        best = 1
        for t in sorted(cfg.threads, reverse=True):
            if t == 1 or t - 1 > spare:
                continue
            if not self.pred.known(model, t):
                if base > 0.002 and self.rng.random() < 0.25:
                    return t        # explore to learn the speed-up
                continue
            if self.pred.predict(model, size, t) <= base / (1 + 0.5 * (t - 1)):
                best = t
                break
        return best

    def _pop_pull(self, now):
        cfg = self.cfg
        while True:
            if cfg.discipline != "fifo":
                if not self.queue:
                    return None
                _, _, r = heapq.heappop(self.queue)
            else:
                if not self.queue:
                    return None
                r = self.queue.popleft()
            if cfg.expire and cfg.expire_mode == "drop":
                if now > r.deadline:
                    self.outstanding -= 1
                    self._finish(r, "expired", r.arrive, now, 0, 1)
                    continue
            elif cfg.expire and self._warm():
                if now + 0.8 * self.pred.predict(r.model, r.size, 1) > r.deadline:
                    self.outstanding -= 1
                    self._finish(r, "expired", r.arrive, now, 0, 1)
                    continue
            return r

    def _dispatch(self):
        cfg = self.cfg
        now = time.perf_counter()
        if cfg.mode == "pull":
            while self.tokens > 0 and self.idle and self.queue:
                if cfg.batch > 1 and cfg.discipline == "fifo":
                    head = self.queue[0]
                    if head.model in BATCHABLE:
                        same = sum(1 for r in self.queue if r.model == head.model)
                        waited = (now - head.arrive) * 1e3
                        if same < cfg.batch and waited < cfg.batch_wait_ms:
                            self._arm_timer(cfg.batch_wait_ms - waited)
                            return
                r = self._pop_pull(now)
                if r is None:
                    return
                reqs = [r]
                if cfg.batch > 1 and r.model in BATCHABLE:
                    keep = collections.deque()
                    rows = r.size
                    while self.queue and len(reqs) < cfg.batch:
                        q = self.queue.popleft()
                        if q.model == r.model and rows + q.size <= MAX_ROWS:
                            reqs.append(q)
                            rows += q.size
                        else:
                            keep.append(q)
                    keep.extend(self.queue)
                    self.queue = keep
                free = self.tokens
                t = self._pick_threads(r.model, r.size, free, self._qlen())
                t = min(t, free)
                self._launch(reqs, t, self.idle.pop(), now)
        else:
            for w in range(self.C):
                if w in self.idle and self.wq[w]:
                    r = self.wq[w].popleft()
                    self.idle.remove(w)
                    self._launch([r], 1, w, now)

    def _arm_timer(self, ms):
        if self.timer is not None:
            return
        loop = asyncio.get_running_loop()

        def fire():
            self.timer = None
            self._dispatch()
        self.timer = loop.call_later(max(ms, 0.1) / 1e3, fire)

    def _launch(self, reqs, t, worker, now):
        size = sum(r.size for r in reqs)
        model = reqs[0].model
        pred = self.pred.predict(model, size, t)
        jid = next(self.jobs)
        self.tokens -= t
        self.running[jid] = Job(jid, reqs, model, size, t, worker, now, pred)
        self.conns[worker].send((jid, model, size, reqs[0].seed, t))

    # ---------------- completion
    def _on_reply(self, widx):
        conn = self.conns[widx]
        while conn.poll():
            jid, wall, cpu = conn.recv()
            now = time.perf_counter()
            job = self.running.pop(jid)
            self.tokens += job.t
            self.idle.append(widx)
            self.pred.observe(job.model, job.size, job.t, wall)
            for r in job.reqs:
                self.outstanding -= 1
                met = (now - r.arrive) <= r.deadline_ms / 1e3
                if self.cfg.adapt:
                    self.win_n += 1
                    self.win_miss += (not met)
                    if self.win_n >= self.cfg.win:
                        f = self.win_miss / self.win_n
                        if f > self.cfg.eps:      # multiplicative increase of wait safety factor
                            self.alpha = min(2.0, self.alpha * (1 + self.cfg.beta))
                        else:                      # gentle decrease
                            self.alpha = max(1.0, self.alpha * (1 - self.cfg.gamma))
                        self.win_n = self.win_miss = 0
                self._finish(r, "ok", r.arrive, now, wall, job.t, start=job.start,
                             batch=len(job.reqs), cpu=cpu / len(job.reqs))
        t0 = time.perf_counter_ns()
        self._dispatch()
        self._acct(t0)

    def _finish(self, req, status, arrive, end, service, t, start=None, batch=1, cpu=0.0):
        self.counts[status] += 1
        self.records.append((req.id, req.model, req.size, req.deadline_ms, status,
                             arrive, start if start is not None else end, end, service, t, batch, cpu))
        if not req.fut.done():
            req.fut.set_result({"status": status, "queue_ms": ((start if start else end) - arrive) * 1e3,
                                "service_ms": service * 1e3, "threads": t, "batch": batch})

    # ---------------- sampling
    def sample(self):
        self.samples.append((time.perf_counter(), self._qlen(), self.C - self.tokens, self.outstanding,
                             self.alpha))

    def dump(self):
        return {
            "cfg": self.cfg.to_json(),
            "records": self.records,
            "samples": self.samples,
            "counts": dict(self.counts),
            "overhead_ns": self.overhead_ns,
            "overhead_n": self.overhead_n,
        }
