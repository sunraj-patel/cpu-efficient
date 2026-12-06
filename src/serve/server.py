"""aiohttp front-end around Engine.

POST /infer   {"model","size","deadline_ms","seed"}  -> 200 ok | 429 rejected | 504 expired
POST /reset   clear records
GET  /dump    JSON of per-request records, samples and resource usage
GET  /metrics Prometheus text format
Request payloads are synthesised inside the worker from (model,size,seed) to isolate
compute from network/serialisation cost; this is a documented limitation.
"""
import argparse
import asyncio
import json
import os
import time

import psutil
from aiohttp import web

from src.serve.engine import Engine, Req, preset


def make_app(engine: Engine):
    proc = psutil.Process(os.getpid())
    state = {"ids": 0, "res": []}

    async def infer(request):
        d = await request.json()
        now = time.perf_counter()
        state["ids"] += 1
        fut = asyncio.get_running_loop().create_future()
        dl = float(d["deadline_ms"])
        req = Req(state["ids"], d["model"], int(d["size"]), now, now + dl / 1e3, dl, fut,
                  seed=int(d.get("seed", state["ids"])))
        engine.submit(req)
        res = await fut
        code = 200 if res["status"] == "ok" else (429 if res["status"].startswith("rejected") else 504)
        return web.json_response(res, status=code)

    async def reset(request):
        engine.reset()
        state["res"].clear()
        return web.json_response({"ok": True})

    async def dump(request):
        d = engine.dump()
        d["resources"] = state["res"]
        return web.json_response(d)

    async def metrics(request):
        c = engine.counts
        lines = [f"cpu_eff_queue_len {engine._qlen()}", f"cpu_eff_running_cores {engine.C - engine.tokens}",
                 f"cpu_eff_alpha {engine.alpha:.4f}"]
        for k, v in c.items():
            lines.append(f'cpu_eff_requests_total{{status="{k}"}} {v}')
        return web.Response(text="\n".join(lines) + "\n")

    def tree_times():
        tot = 0.0
        rss = 0
        ps = [proc] + proc.children(recursive=True)
        for p in ps:
            try:
                t = p.cpu_times()
                tot += t.user + t.system
                rss += p.memory_info().rss
            except psutil.Error:
                pass
        return tot, rss, len(ps)

    async def sampler():
        last = time.perf_counter()
        psutil.cpu_percent(None)
        while True:
            await asyncio.sleep(0.1)
            engine.sample()
            now = time.perf_counter()
            if now - last >= 1.0:
                last = now
                cpu, rss, n = tree_times()
                state["res"].append((now, psutil.cpu_percent(None), cpu, rss, n,
                                     sum(p.num_threads() for p in [proc] + proc.children(recursive=True)
                                         if p.is_running())))

    async def on_start(app):
        await engine.start()
        app["sampler"] = asyncio.create_task(sampler())

    async def on_stop(app):
        engine.stop()

    app = web.Application()
    app.router.add_post("/infer", infer)
    app.router.add_post("/reset", reset)
    app.router.add_get("/dump", dump)
    app.router.add_get("/metrics", metrics)
    app.on_startup.append(on_start)
    app.on_cleanup.append(on_stop)
    return app


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--policy", default="sync")
    ap.add_argument("--cores", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--models", default="logreg_tab,lgbm_tab,xgb_tab,rf_pipe,mlp,cnn,tiny_bert")
    ap.add_argument("--profile", default="")
    ap.add_argument("--over", default="{}", help="JSON overrides of Cfg fields")
    a = ap.parse_args()
    over = json.loads(a.over)
    if "threads" in over:
        over["threads"] = tuple(over["threads"])
    cfg = preset(a.policy, a.cores, a.limit, **over)
    profile = json.load(open(a.profile)) if a.profile else None
    eng = Engine(cfg, a.models.split(","), profile)
    web.run_app(make_app(eng), host="127.0.0.1", port=a.port, print=None, access_log=None)


if __name__ == "__main__":
    main()
