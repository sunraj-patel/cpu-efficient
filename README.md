# cpu-efficient

SLO-aware resource management for CPU-only ML inference serving: a cost-aware,
core-budgeted admission and earliest-deadline-first scheduler, evaluated against tuned
static baselines. Design and literature notes: `docs/`.

## Layout
- `src/zoo/` model zoo (7 ONNX models, seeded), offline profile (`models/profile.json`)
- `src/serve/` serving engine (`engine.py`), HTTP front end (`server.py`), workers
- `src/load/gen.py` deterministic trace generator (Poisson, MMPP) + open-loop client
- `src/exp/` run one experiment (`run.py`), experiment grids E1-E4 (`suite.py`)
- `src/analysis/` metrics, statistics, tables, figures (`report.py`)
- `results/raw/` raw per-request logs (not committed); `results/` summary, tables, figures

## Reproduce
```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m src.zoo.build && .venv/bin/python -m src.zoo.profile
.venv/bin/python -m src.exp.suite E1 --reps 6   # also E2, E3, E4
.venv/bin/python -m src.analysis.report
```
Docker: `docker build -t cpu-efficient .` then run the suite with `--cpus` limits (see Dockerfile).
The Dockerfile has not been built or tested on the development machine (no Docker available).

## Caveats
Developed and measured on an Apple M3 Pro (macOS, no core pinning, no energy counters).
See the manuscript's threats-to-validity section.


## Raw data
`results/raw/` (per-request logs, ~500 runs) is not committed. A compressed archive is attached to the GitHub release when published; until then regenerate it with `python -m src.exp.suite <E1..E6>`.
