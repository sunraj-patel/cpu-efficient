# Pre-submission audit (2026-12-22)

Status: **do not submit**. Nothing has been uploaded. Editorial Manager is stopped at article-type selection (it also asks for an authenticated ORCID link).

## 1. The main claim
SLO-met fraction, mechanism vs fixed L=8, E5 (script: `src/analysis/floor_split.py`):

| Workload | Deadline at the 8 ms floor (47% of requests) | Deadline above the floor (53%) |
|---|---|---|
| Poisson | 0.862 vs 0.699 | 0.722 vs 0.743 (loses 10/10) |
| Bursty | 0.855 vs 0.702 | 0.713 vs 0.744 (loses 10/10) |

The aggregate numbers reproduce, but the gain is a redistribution toward cheap, tight-deadline requests. tiny_bert loses in every repetition.

## 2. Problems that need a rerun
- No shortest-job-first baseline and no sweep of the deadline floor.
- Thread budgeting was barely exercised (under 0.1% of jobs used more than one thread; 4 threads impossible with C=2).
- Thread speed-up was profiled on one CPU (`slurm/ce_job.sh`), so the 1.0x column is an artefact.
- MMPP traces start in the low state and last 12 s: realised load differs from nominal (E3 1059 not 1143; E4 841/1524/2401).

## 3. Text fixes (no rerun)
- "Run once, no cluster result seen" is false (an earlier campaign was run). E5/E6 reuse seeds 55/66.
- "No single fixed L is best" is false: L=8 is best at every E1 rate.
- Controller time (~15 us) is per call, about 27 us per request.
- Rate scale range, first-campaign send lags, E3/E4/E5 fixed-L lists, batching description, 480 vs 470 MB.
- Highlight 3 holds only for EDF+drop. Thread-budgeting "no benefit" must go.
- Printed internal note in reference [26]. Wrong Persephone title; several preprints are now published.
- Clockwork and Orloj already drop predicted-miss requests: credit them, cite Orloj.
- No funding statement.
- Abstract is about 400 words.

## 4. Figures
- Both diagrams have collisions and do not match `src/serve/engine.py` (predictor also feeds admission, expiry path missing, not AIMD).
- ECDF and resources plots use the lightest of five burst runs (655 req/s).
- Burst error bars go below zero; policies hide behind each other; load-sweep "rejected" omits expiries.
- Smallest text is 4.6-5.5 pt at print size.

## 5. Repository (before any submission)
- `origin/main` is 4 commits behind and lacks the paper's data. No licence; models and raw logs are not released.
- `results/cluster_analysis2/results/raw/E*` are absolute symlinks.
- The public repo holds old drafts and journal-selection notes.
