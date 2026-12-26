#!/bin/bash
#SBATCH --partition=small
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=48
#SBATCH --exclusive
#SBATCH --mem=64G
#SBATCH --time=01:00:00
#SBATCH --output=/scratch/sunrajp23/cpueff/logs/%x_%j.out
# Frozen profile for a campaign (1 CPU, as the server sees it) plus a separate 4-CPU profile for thread speed-up.
BASE=/scratch/sunrajp23/cpueff
RUN=$BASE/profile_${SLURM_JOB_ID}
mkdir -p $RUN && cp -r $BASE/src $BASE/models $RUN/ && cd $RUN
PY=$BASE/venv/bin/python
export OMP_NUM_THREADS=1 PYTHONPATH=$RUN
lscpu | grep -E "Model name|^CPU\(s\)|Thread|Core|Socket"
taskset -c 20-23 $PY -m src.zoo.profile --threads 1,2,4 || exit 1
cp models/profile.json $BASE/profile_4cpu.json
taskset -c 20 $PY -m src.zoo.profile --threads 1,2,4 || exit 1
cp models/profile.json $BASE/profile_frozen.json
sha256sum $BASE/profile_frozen.json $BASE/profile_4cpu.json
