# Cluster replication (Sanganak, Linux, exclusive 48-core node, pinned cores)

Jobs 803854 to 803859 (E1 to E6), all exit 0, 665 runs, all passed the service-time QC (max ratio 1.27 against the 1.6 limit).
Node: Xeon Platinum 8268, rate scale 1.431. Server on CPUs 0-5, client on 12-15. Raw logs: results/cluster/ (not in git, 2.3 GB).
Analysis outputs: results/cluster_analysis/results/{summary.csv,tables,figs}. Produced with the unchanged src/analysis/report.py.
Mac results (results/raw, 425 runs) are kept separate and are not mixed with these.

## SLO-met fraction (mean over runs)
E5 (confirmatory, 2 workloads x 10 reps, pooled n=20): sync 0.119, fixed16 0.457, fixed8 0.725, slo 0.781.
slo minus fixed8 = +0.057, wins 20/20, exact paired Wilcoxon p < 1e-4 (pooled across the two workloads).
This is a smaller margin than on the Mac (0.887 vs 0.732), so the Mac effect size was larger than the cluster one.

E6 (n=16): edf_drop 0.432, fixed2 0.500, fifo_drop 0.507, fixed3 0.617, fixed4 0.675, fixed8 0.720, fixed6 0.721,
fixed8_drop 0.723, edf_predexp 0.777, slo 0.780.
slo vs edf_predexp: +0.003, p = 0.105, 10/16 wins. They are indistinguishable.
Deadline dropping on a fixed limit (fixed8_drop) adds nothing over fixed8. Plain EDF with drop-when-expired is the worst.

E3 ablations (n=6, min attainable p = 0.031): full 0.696; no EDF (FIFO) 0.470; no cost model 0.505; oracle predictor 0.655
(oracle is lower than online, so the online predictor is not the bottleneck); no admission 0.674; no adaptive alpha 0.690;
no thread budgeting 0.698 (no effect, p = 0.22).

## What this changes in the manuscript (not yet edited)
- The gain over the best fixed limit is about 6 points on Linux, not 15. Abstract and claims must be reworded.
- The benefit comes from EDF ordering plus cost-aware expiry of requests predicted infeasible. Admission control,
  alpha adaptation and thread budgeting contribute little or nothing here. The core-token thread budgeting claim should be dropped or marked negative.
- edf_predexp matches the full mechanism, so the simpler variant is sufficient.
- The Mac and cluster results must both be reported, as separate platforms.
