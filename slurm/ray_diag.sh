#!/bin/bash
#SBATCH --partition=small
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=48
#SBATCH --exclusive
#SBATCH --mem=64G
#SBATCH --time=00:30:00
#SBATCH --output=/scratch/sunrajp23/cpueff/logs/%x_%j.out
# Find why the Ray Serve baseline failed: same server, four configurations, sequential then 300 req/s.
BASE=/scratch/sunrajp23/cpueff
RUN=$BASE/diag_${SLURM_JOB_ID}
mkdir -p $RUN && cp -r $BASE/src $BASE/models $RUN/ && cd $RUN
export OMP_NUM_THREADS=1 PYTHONPATH=$RUN
cat > probe.py <<'PY'
import asyncio, time, json, collections, urllib.request, aiohttp
U = "http://127.0.0.1:8080"
for _ in range(400):
    try:
        urllib.request.urlopen(U + "/metrics", timeout=1).read(); break
    except Exception:
        time.sleep(0.5)
time.sleep(5)
async def main():
    async with aiohttp.ClientSession() as s:
        async def one(i):
            t = time.perf_counter()
            async with s.post(U + "/infer", json={"model": "mlp", "size": 4, "deadline_ms": 50, "seed": i}) as r:
                await r.read()
                return r.status, (time.perf_counter() - t) * 1e3
        for tag, coros in (("sequential", None), ("300rps", 1)):
            if coros is None:
                out = [await one(i) for i in range(100)]
            else:
                tasks = []
                for i in range(1500):
                    tasks.append(asyncio.create_task(one(i))); await asyncio.sleep(1 / 300)
                out = await asyncio.gather(*tasks)
            lat = sorted(l for _, l in out)
            print(tag, dict(collections.Counter(c for c, _ in out)), "p50 %.1f p99 %.1f ms" % (lat[len(lat)//2], lat[int(len(lat)*.99)]), flush=True)
asyncio.run(main())
PY
for cfg in "1 0-5" "0 0-5" "1 0-47" "0 0-47"; do
  set -- $cfg
  echo "=== THROUGHPUT_OPTIMIZED=$1 cpus=$2"
  RAY_SERVE_THROUGHPUT_OPTIMIZED=$1 taskset -c $2 $BASE/venv_ray/bin/python -m src.serve.ray_server --cores 2 --limit 16 > ray_$1_$2.log 2>&1 &
  P=$!
  timeout 300 taskset -c 12-15 $BASE/venv/bin/python probe.py
  kill -INT $P; sleep 45; kill -9 $P 2>/dev/null
  echo "leftover processes: $(pgrep -u $USER -fc 'ray::|raylet|haproxy|gcs_server')"
  $BASE/venv_ray/bin/ray stop --force > /dev/null 2>&1; sleep 5
  grep -iE "error|warn" ray_$1_$2.log | cut -c1-200 | head -8
done
