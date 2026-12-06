# Phase 1: Literature Review, Novelty Assessment and Recommended Design

Status: DRAFT. Source notes are in `docs/lit/`. Most citations there were checked only against search snippets or abstracts, and each file marks what is UNVERIFIED. Nothing here is citable until the PDFs are read. Journal metrics come from third-party aggregators only (primary sites returned 403) and must be re-checked on SCImago/JCR/Scopus before submission.

## 1. Literature review (summary)

Three bodies of work bear on the problem. None addresses it directly.

**GPU/datacenter serving systems** (Clipper, Clockwork, INFaaS, Nexus, Shepherd, Cocktail, AlpaServe, Orca). They treat latency SLOs as first-class and use batching, model selection and predictability-oriented scheduling. Their cost models rest on GPU properties, mainly deterministic kernel latency and large batch gains. Clockwork's predictability argument depends on that determinism. On a shared CPU, service time depends on core contention, intra-op thread count and cache state, so the argument transfers only partly.

**Overload and admission control** (CoDel, DAGOR, Breakwater, adaptive LIFO, Netflix concurrency-limits, TCP Vegas-style limits). These give the control-theory vocabulary: delay-based signals, AIMD or gradient limit updates and priority-aware shedding. They are service-agnostic. They do not use per-request cost, and they do not model a request's own internal parallelism (ONNX Runtime intra-op threads) competing with inter-request concurrency.

**Tail-latency and size-aware scheduling** (Tail at Scale, Shinjuku, Shenango, Caladan, Persephone/DARC, SSJF, S3). Size-aware scheduling and service-time prediction are well established, mostly for microsecond RPC systems and LLM output-length prediction. Persephone's DARC (core reservation by request type) is the closest conceptual neighbour.

**CPU inference specifically.** ONNX Runtime and OpenVINO Model Server expose thread knobs but no SLO control. The nearest research found was Hera (multi-model CPU/NPU-style co-location, KAIST) and two 2026 arXiv preprints (Roca & Beltran; GDEV-AI), none read in full. The search found no paper that combines SLO-aware admission, thread budgeting and cost prediction for heterogeneous CPU model endpoints. That is an absence of evidence in a limited search, not proof of novelty. A targeted second search is required before any novelty claim.

## 2. Novelty matrix

Legend: Y = yes, P = partial, N = no, ? = unverified. Entries are from abstracts and snippets only.

| System | CPU-first | Per-request cost prediction | SLO/deadline-aware | Admission control | Core/thread budgeting | Multi-model heterogeneous | Degradation routing |
|---|---|---|---|---|---|---|---|
| Clipper | P | N | Y | N | N | Y | Y (selection) |
| Clockwork | N | P (deterministic) | Y | Y | N | Y | N |
| INFaaS | N | N | Y | P | N | Y | Y |
| Triton / TF-Serving | P | N | N | P (queue limits) | P (instance groups) | Y | N |
| ONNX RT / OVMS | Y | N | N | N | P (static) | P | N |
| DAGOR / Breakwater | N | N | Y | Y | N | N | N |
| Persephone (DARC) | N | P (type) | Y | N | Y (core reservation) | N | N |
| SSJF / S3 | N | Y (LLM length) | P | N | N | N | N |
| Hera | P | ? | ? | ? | P | Y | ? |
| **Proposed** | Y | Y | Y | Y | Y | Y | optional |

The only combination that looks open is cost prediction plus admission plus intra-op/inter-request thread budgeting on CPU. Each ingredient exists elsewhere. The contribution would be the coupling and its empirical characterisation, not any single mechanism. A reviewer can fairly call this incremental. The paper has to earn its claim through evidence, including negative results.

## 3. Three candidate contributions

**A. Cost-aware SLO admission with EDF dispatch.** An online per-endpoint service-time predictor (features: payload size, batch size, model id; EWMA or quantile regression) feeds two decisions. Admit only if predicted completion before the deadline is feasible given the queue, otherwise reject early. Dispatch by earliest deadline. Risk: strong prior art for each part. Gain is largest under bursts and mixed deadlines.

**B. Core-budgeted concurrency control.** Treat the CPU core count as the budget `C`. Choose `(workers w, intra-op threads t)` per endpoint with `w*t <= C`, and adapt the global in-flight limit by a gradient/AIMD rule on queueing delay. Risk: gains may reduce to "tune threads correctly", which a strong static baseline also does. Needs a carefully tuned static grid as baseline.

**C. Model-aware degradation routing.** Under predicted SLO violation, route to a cheaper sibling model (for example a distilled or smaller transformer) with a defined accuracy penalty. Risk: needs accuracy measurement and a multi-model family, and it widens scope.

## 4. Feasibility assessment

Local machine: Apple M3 Pro, 11 cores (heterogeneous performance and efficiency cores), 18 GB RAM, macOS, Python 3.13, no Docker, no ONNX Runtime installed.

- Feasible locally: all tabular, tree, scikit-learn and small neural models, with ONNX Runtime (pip). Load generation and the controller run fine.
- Not available locally: Linux cgroups, `taskset` pinning, `perf` context-switch counters, frequency control, RAPL energy. macOS can supply `psutil` CPU time and RSS, but not core isolation or reliable power measurement.
- Consequence: the mandate asks for ordinary Linux and controlled CPU limits. Results from this Mac would need the caveat "Apple Silicon, no pinning, P/E cores". They also cannot support core-availability sensitivity beyond thread-count limits.
- Therefore the credible plan is: develop and smoke-test here, then run the final experiments on a Linux x86 machine (cloud VM with 4 to 16 vCPU, or a lab machine) inside Docker with `--cpus` limits. Energy is excluded unless RAPL is present.
- Transformer: a small model (for example DistilBERT or MiniLM, ONNX int8) is feasible on CPU, with large service-time variance, which is useful for the study.
- Datasets: public only (for example OpenML/UCI tabular sets, scikit-learn datasets, MNIST/CIFAR-small, GLUE-style text). Realistic arrival traces: Azure Functions public trace if available. This needs verifying. Otherwise synthetic MMPP/Pareto bursts, clearly labelled synthetic.

## 5. Recommended design

**Core contribution: A + B combined, "core-budgeted, cost-aware SLO admission and EDF scheduling".** They share one predictor and one budget, so they form one mechanism and not unrelated tweaks. Contribution C is kept out of the core claim and run only as an ablation or extension if time permits.

Research question (not assumed positive): does coupling predicted per-request cost with core-budgeted concurrency and deadline-aware admission improve SLO goodput (requests completing within deadline per second) over tuned static, fixed-limit and open-source-server baselines, and under which workloads does it fail?

Objective: maximise goodput `G = rate of requests finished within deadline`, subject to `P(latency <= d) >= 1 - epsilon` for admitted requests and total threads `<= C`. Secondary: CPU-seconds per good request.

Baselines: synchronous (one process per core), asyncio with no limit, fixed concurrency limit (grid-tuned per workload), fixed dynamic batching, least-loaded routing, and a tuned open-source server (Triton CPU or OpenVINO Model Server if installable, else ONNX Runtime Server / TorchServe).

Ablations: no predictor (queue-length only), no EDF (FIFO), no thread budgeting, no admission control, oracle predictor (upper bound), and predictor with injected error (limited observability).

Reporting: at least 10 repeated runs per cell, 95% bootstrap confidence intervals, Mann-Whitney or paired tests with effect sizes, all negative results kept.

Venue (provisional): Journal of Systems Architecture or Journal of Systems and Software, pending re-checked metrics. The contribution is systems/empirical, which fits both. Future Generation Computer Systems is a fallback. Neither choice is final.

## 6. Open items

1. Verify key papers against PDFs: Clockwork, Breakwater, DAGOR, Persephone, Hera, Roca & Beltran, GDEV-AI.
2. Targeted second novelty search for CPU-specific SLO admission with thread budgeting.
3. Decide where final Linux experiments run.
4. Confirm journal metrics from primary sources.
