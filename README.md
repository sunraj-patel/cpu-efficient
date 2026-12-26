# cpu-efficient

Meeting request deadlines in CPU-only ML inference serving. One serving engine in which every policy is a
configuration: queue order (shortest predicted job, earliest deadline, FIFO), dropping of predicted misses,
fixed concurrency limits and the earlier admission-control design. Code for the manuscript in
`submission_fgcs/`.

## Layout
- `src/zoo/` seven ONNX models and the offline service-time profile
- `src/serve/` engine (`engine.py`), HTTP front end, workers, Ray Serve baseline (`ray_server.py`)
- `src/load/gen.py` trace generator (Poisson, bursty, trace replay) and open-loop client
- `src/exp/` run one experiment (`run.py`), experiment grids (`suite.py`)
- `src/analysis/` `e7.py` (pre-specified analysis), `e7_starve.py` (cost deciles), `paper_assets.py` (figures and tables)
- `slurm/` cluster job scripts
- `docs/04-protocol-e7.md` decision rule written before the main runs; `05`, `06` follow-ups and deviations
- `results/e7/`, `results/e8/` summaries behind the manuscript; `results/cluster_analysis2/` the earlier campaign

## Reproduce
```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m src.zoo.build && .venv/bin/python -m src.zoo.profile
.venv/bin/python -m src.exp.suite E7 --reps 10    # cluster settings (pinning, load scale): slurm/ce_job.sh
.venv/bin/python -m src.analysis.paper_assets     # figures and tables from results/e7 and results/e8
```
Trace replay (E8) needs `data/AzureLLMInferenceTrace_conv.csv` from
https://github.com/Azure/AzurePublicDataset.

## Not included
Raw per-request logs are too large to commit; they are available from the author on request.
The Dockerfile has not been built, and `colab/` predates the current experiments.
