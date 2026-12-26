# Results of E7 against its rule, and follow-up runs E9/E10 (written 2026-12-26)

## E7 outcome
- edf_predexp beats the better fixed limit at floor 8 on overall and macro SLO-met in both workloads
  (Holm p = 0.0078).
- sjf_predexp beats edf_predexp on both metrics in every cell. By the pre-written rule, no benefit is
  attributed to deadline ordering. The paper's method is therefore sjf_predexp, which entered E7 as a
  comparator. Its tests against fixed limits are additions, not part of the rule.
- sjf_predexp loses on the most expensive tenth of requests. This is reported with the headline.

## Deviations
- E8 Ray Serve cells are invalid: with RAY_SERVE_THROUGHPUT_OPTIMIZED=1 almost every request failed.
  A diagnostic job (slurm/ray_diag.sh) showed the default proxy works. E9 reruns Ray with it, adds a
  100 req/s load, and repeats sjf_predexp and fixed8 in the same job. One rerun only.
- E8 repetitions are overlapping windows of one trace, so they are not independent; E8/E9 are
  reported as means and ranges, without p-values.

## E10 (decided after seeing E7)
Floor 8 ms, both synthetic workloads, E7 seeds, 10 repetitions: sjf_predexp, the same without expiry,
and the same with a per-model mean cost that ignores input size. Exploratory.
