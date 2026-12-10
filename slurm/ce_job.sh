#!/bin/bash
#SBATCH --partition=small
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=48
#SBATCH --exclusive
#SBATCH --time=24:00:00
#SBATCH --output=/scratch/sunrajp23/cpueff/logs/%x_%j.out
# usage: sbatch -J ce_E1 slurm/ce_job.sh E1 4      (experiment, repetitions)
EXP=${1:-SMOKE}; REPS=${2:-4}
BASE=/scratch/sunrajp23/cpueff
RUN=$BASE/run_${EXP}_${SLURM_JOB_ID}
mkdir -p $RUN $BASE/logs
cp -r $BASE/src $BASE/models $RUN/ && cd $RUN
PY=$BASE/venv/bin/python
echo "== node $(hostname) $(date)"; lscpu | grep -E "Model name|^CPU\(s\)|Thread|Core|Socket|NUMA node[0-9]"; python3 -c "import os;print('allowed cpus',len(os.sched_getaffinity(0)))"
export OMP_NUM_THREADS=1 CE_SERVER_CPUS=0-5 CE_CLIENT_CPUS=12-15 CE_CLIENT_PROCS=${CE_CLIENT_PROCS:-4} PYTHONPATH=$RUN
taskset -c 20 $PY -m src.zoo.profile --threads 1,2,4 > profile.log 2>&1 || { echo PROFILE FAILED; tail profile.log; exit 1; }
export CE_RATE_SCALE=$($PY -m src.exp.ratio)
echo "rate scale $CE_RATE_SCALE"
if [ "$EXP" = SMOKE ]; then
  for p in fixed slo; do $PY -m src.exp.run --policy $p --limit 8 --cores 2 --rate $(python3 -c "print(int(1000*$CE_RATE_SCALE))") --duration 10 --out results/raw/smoke; done
  $PY -m src.analysis.metrics results/raw/smoke/*.json | tr -d '\n' | sed 's/}{/}\n{/g'
else
  $PY -m src.exp.suite $EXP --reps $REPS
fi
echo "== done $(date)"
