#!/bin/bash
#SBATCH --partition=small
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=48
#SBATCH --exclusive
#SBATCH --mem=64G
#SBATCH --time=24:00:00
#SBATCH --output=/scratch/sunrajp23/cpueff/logs/%x_%j.out
# usage: sbatch -J ce_E1 slurm/ce_job.sh E1 4      (experiment, repetitions)
EXP=${1:-SMOKE}; REPS=${2:-4}
BASE=/scratch/sunrajp23/cpueff
RUN=$BASE/run_${EXP}_${SLURM_JOB_ID}
mkdir -p $RUN $BASE/logs
cp -r $BASE/src $BASE/models $RUN/ && { [ ! -d $BASE/data ] || cp -r $BASE/data $RUN/; } && cd $RUN
export CE_RAY_PY=$BASE/venv_ray/bin/python
PY=$BASE/venv/bin/python
echo "== node $(hostname) $(date)"; lscpu | grep -E "Model name|^CPU\(s\)|Thread|Core|Socket|NUMA node[0-9]"; python3 -c "import os;print('allowed cpus',len(os.sched_getaffinity(0)))"
export OMP_NUM_THREADS=1 CE_SERVER_CPUS=0-5 CE_CLIENT_CPUS=12-15 CE_CLIENT_PROCS=${CE_CLIENT_PROCS:-4} PYTHONPATH=$RUN
if [ -n "$CE_PROFILE" ]; then   # frozen profile shared by all jobs of a campaign
  cp "$CE_PROFILE" models/profile.json || exit 1
else
  taskset -c 20 $PY -m src.zoo.profile --threads 1,2,4 > profile.log 2>&1 || { echo PROFILE FAILED; tail profile.log; exit 1; }
fi
sha256sum models/profile.json
export CE_RATE_SCALE=$($PY -m src.exp.ratio)
echo "rate scale $CE_RATE_SCALE"
if [ "$EXP" = SMOKE ]; then
  $PY - <<'PYEOF' || { echo SMOKE FAILED; exit 1; }
import json
from src.exp import suite
from src.exp.run import run_one
from src.analysis.e7 import run_metrics
js = suite.jobs("E7", 1)
print("E7 jobs at 10 reps:", len(suite.jobs("E7", 10)))
for e, lab, pol, c, lim, o, w, rep in js:
    if w["min_deadline_ms"] == 8 and w["process"] == "poisson":
        m = run_metrics(json.load(open(run_one(pol, c, lim, o, w, rep, "results/raw/smoke/f8", tag=lab + "_"))))
        print(lab, w["rate"], {k: round(m[k], 3) for k in ("all", "macro", "at_floor", "above_floor", "p99_ms", "n")}, flush=True)
PYEOF
elif [ "$EXP" = SMOKE8 ]; then
  $PY - <<'PYEOF' || { echo SMOKE8 FAILED; tail -30 server_ray.log; exit 1; }
import json
from src.exp import suite
from src.exp.run import run_one
from src.analysis.e7 import run_metrics
for e, lab, pol, c, lim, o, w, rep in suite.jobs("E8", 1):
    if w["min_deadline_ms"] == 8 and abs(w["rate"] / suite.jobs("E8", 1)[0][6]["rate"] - 1) < 1e-9:
        d = json.load(open(run_one(pol, c, lim, o, w, rep, "results/raw/smoke/f8", tag=lab + "_")))
        m = run_metrics(d)
        codes = {}
        for r in d["client"]:
            codes[r[7]] = codes.get(r[7], 0) + 1
        print(lab, w["rate"], {k: round(m[k], 3) for k in ("all", "macro", "p99_ms")}, codes, flush=True)
        assert codes.get(200, 0) > 0, lab
PYEOF
else
  $PY -m src.exp.suite $EXP --reps $REPS
fi
echo "== done $(date)"
