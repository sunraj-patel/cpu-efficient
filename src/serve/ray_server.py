"""External baseline: the same ONNX models served by stock Ray Serve, same HTTP request format.

`cores` replicas, one request at a time each; admission is Ray Serve's own bounded queue
(`--limit` = max_queued_requests, 503 when full). Ray Serve has no per-request deadline, so none is
emulated. Access logging is off. The default proxy is used: the HAProxy "throughput optimised" mode failed here.
"""
import argparse
import json
import os
import signal
import threading

os.environ.setdefault("RAY_SERVE_THROUGHPUT_OPTIMIZED", "0")   # "1" rejected most requests on this cluster
os.environ.setdefault("RAY_USAGE_STATS_ENABLED", "0")

import numpy as np
import ray
from ray import serve
from starlette.requests import Request
from starlette.responses import JSONResponse

EMPTY_DUMP = {"cfg": {"name": "ray"}, "records": [], "samples": [], "counts": {}, "overhead_ns": 0,
              "overhead_n": 0, "resources": []}


class Model:
    def __init__(self, models):
        from src.zoo.runtime import ZooModel
        self.sess = {m: ZooModel(m, intra_threads=1) for m in models}
        rng = np.random.default_rng(0)
        for z in self.sess.values():
            for _ in range(3):
                z.run(z.size_range[0], rng)

    async def __call__(self, request: Request):
        if request.url.path == "/infer":
            d = await request.json()
            self.sess[d["model"]].run(int(d["size"]), np.random.default_rng(int(d.get("seed", 0))))
            return JSONResponse({"status": "ok"})
        return JSONResponse(EMPTY_DUMP)   # /metrics, /reset, /dump


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cores", type=int, default=2)
    ap.add_argument("--limit", type=int, default=8)
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--models", default="logreg_tab,lgbm_tab,xgb_tab,rf_pipe,mlp,cnn,tiny_bert")
    a = ap.parse_args()
    stop = threading.Event()
    ray.init(num_cpus=6, include_dashboard=False, log_to_driver=False,
             runtime_env={"env_vars": {"PYTHONPATH": os.getcwd(), "OMP_NUM_THREADS": "1"}})
    serve.start(http_options={"host": "127.0.0.1", "port": a.port})
    dep = serve.deployment(num_replicas=a.cores, max_ongoing_requests=1, max_queued_requests=a.limit,
                           ray_actor_options={"num_cpus": 1},
                           logging_config={"enable_access_log": False})(Model)
    serve.run(dep.bind(a.models.split(",")), route_prefix="/")
    signal.signal(signal.SIGINT, lambda *_: stop.set())
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    stop.wait()
    serve.shutdown()
    ray.shutdown()


if __name__ == "__main__":
    main()
