# E7 protocol (written 2026-12-22, before any E7 run)

## Question
Does deadline ordering with cost-model expiry (`edf_predexp`) serve more requests within deadline
than static limits and than shortest-job-first, without doing so by sacrificing expensive requests?

Earlier experiments (E1-E6, seen) showed that the E5 gain is confined to requests at the 8 ms
deadline floor (`docs/03-presubmission-audit.md`). E7 is designed with that knowledge.

## Design
- Policies: edf_predexp (candidate), sjf_predexp, fifo_predexp, slo (old full mechanism), fixed6,
  fixed8, edf_drop, sync.
- Deadline floor: 4, 8, 16, 32 ms. Workloads: Poisson 1000 req/s; MMPP (ratio 4) 700 req/s; both
  times the node rate scale. 12 s traces, 2 server cores, 10 paired repetitions.
- Seeds 101 (Poisson) and 102 (MMPP), not used before. Request count within 3% of nominal,
  random initial MMPP state.
- One frozen 1-thread profile (`slurm/ce_profile.sh`) sets deadlines and the rate scale for every job.
- Runs with median service-time ratio above 1.6 are repeated and the originals kept (as in E1-E6).

## Metrics
- Primary: (a) SLO-met fraction over all offered requests; (b) macro-average over the seven models of
  per-model SLO-met fraction. Rejected, expired and late requests are failures.
- Secondary: SLO-met for requests at / above the floor, per-model SLO-met, P99 of served requests.

## Decision rule (fixed in advance)
At floor 8 ms, `edf_predexp` is reported as an improvement only if, in both workloads, its mean
paired difference against the better of fixed6/fixed8 (chosen per workload and metric, which favours
the baseline) is positive for (a) and not negative for (b). Paired exact Wilcoxon, two-sided,
Holm correction over the four tests.
- If it passes (a) but fails (b): the result is a redistribution toward cheap requests, and is
  reported as that.
- If sjf_predexp is at least as good on (a) and (b): no benefit is attributed to deadline ordering.
- Floors 4, 16 and 32 ms are reported in full, whatever they show.
