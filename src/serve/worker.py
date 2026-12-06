"""Inference worker process. One per core token. Holds ORT sessions for each thread count."""
import time
import numpy as np


def worker_main(conn, models, thread_opts):
    from src.zoo.runtime import ZooModel
    sess = {}
    for m in models:
        for t in thread_opts:
            sess[(m, t)] = ZooModel(m, intra_threads=t)
    rng = np.random.default_rng(0)
    # warm-up so first requests do not pay lazy-init cost
    for (m, t), z in sess.items():
        for _ in range(3):
            z.run(z.size_range[0], rng)
    conn.send(("ready",))
    while True:
        msg = conn.recv()
        if msg is None:
            break
        job_id, model, size, seed, t = msg
        rng = np.random.default_rng(seed)
        c0 = time.process_time()
        w0 = time.perf_counter()
        sess[(model, t)].run(size, rng)
        w1 = time.perf_counter()
        c1 = time.process_time()
        conn.send((job_id, w1 - w0, c1 - c0))
