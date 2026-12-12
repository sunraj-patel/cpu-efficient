# cpu-efficient

SLO-aware resource management for CPU-only ML inference serving: a cost-aware,
core-budgeted admission and earliest-deadline-first scheduler, evaluated against tuned
static baselines. Design and literature notes: `docs/`.

## Layout
- `src/zoo/` model zoo (7 ONNX models, seeded), offline profile (`models/profile.json`)
- `src/serve/` serving engine (`engine.py`), HTTP front end (`server.py`), workers
- `src/load/gen.py` deterministic trace generator (Poisson, MMPP) + open-loop client
- `src/exp/` run one experiment (`run.py`), experiment grids E1-E6 (`suite.py`); `CE_CLIENT_PROCS` splits the open-loop client over several processes
- `src/analysis/` metrics, statistics, tables, figures (`report.py`)
- `slurm/ce_job.sh` Slurm job used for the cluster campaign (pinning, rate scaling, 4 client processes)
- `results/raw/` raw per-request logs (not committed); `results/` laptop summary, tables, figures
- `results/cluster_analysis2/` summary, tables and figures of the final cluster campaign (665 runs) used in the paper; `docs/02-cluster-results.md` notes the first (single-process client) campaign, superseded

## Reproduce
```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m src.zoo.build && .venv/bin/python -m src.zoo.profile
.venv/bin/python -m src.exp.suite E1 --reps 4   # also E2..E6; see slurm/ce_job.sh for the cluster settings
.venv/bin/python -m src.analysis.report
```
Docker: `docker build -t cpu-efficient .` then run the suite with `--cpus` limits (see Dockerfile).
The Dockerfile has not been built or tested on the development machine (no Docker available).

## Caveats
Primary results: Linux cluster node (Xeon Platinum 8268, pinned cores). Exploratory results: Apple M3 Pro (macOS, no pinning, no energy counters). The Dockerfile has not been built (no Docker available). The Colab notebook has not been run on Colab; its build, profile and smoke steps were dry-run locally from `colab/cpu-efficient.zip`.
See the manuscript's threats-to-validity section.


## Raw data
`results/raw/` (per-request logs, ~500 runs) is not committed. A compressed archive is attached to the GitHub release when published; until then regenerate it with `python -m src.exp.suite <E1..E6>`.
