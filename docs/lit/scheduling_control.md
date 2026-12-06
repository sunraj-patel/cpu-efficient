# Scheduling and Overload Control: Literature Notes

Scope: latency-SLO-aware admission and overload control (a), deadline-aware and tail-tolerant scheduling (b), size- and cost-aware request scheduling (c), and CPU inference multi-tenancy and thread oversubscription interference (d). Each entry gives the citation, the URL used, a two-sentence summary, and its relevance to CPU-based ML inference serving.

Verification key:
- FETCHED: abstract or metadata read directly from the URL.
- SEARCH: metadata taken from search-result snippets; the page itself was not opened.
- UNVERIFIED: could not confirm a detail; flagged inline.

Two corrections to the request: the Breakwater first author is Inho Cho (not Cheng), and the Netflix "Performance Under Load" post is from 2018 (not 2016). The Netflix post is a blog post, not a paper, so it is listed in the notes rather than the main list.

---

## (a) Latency-SLO-aware admission control and overload control

### 1. Controlling Queue Delay (CoDel)
- **Authors:** Kathleen Nichols, Van Jacobson
- **Venue:** Communications of the ACM 55(7), 2012. Standardized as RFC 8289 (IETF AQM WG, Experimental, 2018).
- **Year:** 2012
- **URL:** The 2012 article was located via a PDF copy at https://people.engr.tamu.edu/xizhang/ECEN619/research_papers/ACM_COMMUNICATIONS_2012_2208917.2209336_Controlling_Queue_Delay_Van_Jacobson.pdf (SEARCH). The canonical ACM DOI is UNVERIFIED. RFC 8289 (https://www.rfc-editor.org/rfc/rfc8289) was not opened; its identity comes from the IETF draft listings returned by search (UNVERIFIED as a fetched page).
- **Summary:** CoDel is an active queue management algorithm that tracks the minimum queueing delay over a sliding interval and drops packets when that minimum stays above a target (about 5 ms). It is designed to be parameter-light, so it adapts to changing load without operator tuning.
- **Relevance:** The idea of controlling standing queue delay, not queue length, carries over directly to a CPU inference server's request queue. A server can drop or reject requests once queueing time, not queue depth, exceeds a budget that protects the latency SLO.

### 2. Overload Control for Scaling WeChat Microservices (DAGOR)
- **Authors:** Hao Zhou, Ming Chen, Qian Lin, Yong Wang, Xiaobin She, Sifan Liu, Rui Gu, Beng Chin Ooi, Junfeng Yang
- **Venue:** ACM Symposium on Cloud Computing (SoCC) 2018, pp. 149-161
- **Year:** 2018
- **URL:** https://arxiv.org/abs/1806.04075 (FETCHED)
- **Summary:** DAGOR is a service-agnostic overload control scheme that uses queueing time as the overload signal and sheds requests by a compound business and user priority. It runs in WeChat's backend and is meant to keep the success rate high under overload without service-specific logic.
- **Relevance:** Priority-based shedding plus queue-time detection is a simple template for an admission gate in front of a CPU model server. The priority scheme could separate interactive from batch requests.

### 3. Overload Control for µs-scale RPCs with Breakwater
- **Authors:** Inho Cho, Saeed, Fried, Park, Alizadeh, Belay (surnames as returned by search; full first names UNVERIFIED)
- **Venue:** 14th USENIX OSDI, 2020, pp. 299-314
- **Year:** 2020
- **URL:** https://www.usenix.org/conference/osdi20/presentation/cho (SEARCH)
- **Summary:** Breakwater is a server-driven admission control that issues client credits based on server-side queueing delay, with delay-based active queue management and demand speculation. The authors report lower tail latency and higher goodput than DAGOR under 2x overload.
- **Relevance:** A credit-based gate is a natural fit for a multi-client inference server, since the server controls how many requests each client may have in flight. The design targets microsecond RPCs, so the absolute numbers do not transfer to millisecond-scale model inference.

### 4. Fail at Scale: Reliability in the Face of Rapid Change
- **Authors:** Ben Maurer (Facebook)
- **Venue:** ACM Queue, May/June 2015; also Communications of the ACM 58(11), 2015, pp. 44-49
- **Year:** 2015
- **URL:** https://queue.acm.org/detail.cfm?id=2839461 (SEARCH)
- **Summary:** The article describes Facebook's production overload mitigations, including CoDel-style queue timeouts, adaptive LIFO queueing, and concurrency control. Its central point is that when queues form, serving the newest requests first, while dropping stale ones, keeps more requests within their deadlines.
- **Relevance:** Adaptive LIFO and queue timeouts are cheap changes to a CPU inference server's request queue. Under bursty overload, they can keep the fraction of requests that meet the SLO higher than strict FIFO.

### 5. TCP Vegas: End to End Congestion Avoidance on a Global Internet
- **Authors:** Lawrence S. Brakmo, Larry L. Peterson
- **Venue:** IEEE Journal on Selected Areas in Communications 13(8), 1995, pp. 1465-1480. Earlier version: SIGCOMM 1994.
- **Year:** 1995
- **URL:** https://cseweb.ucsd.edu/~rbraud/jsac.pdf (SEARCH; the PDF was not opened)
- **Summary:** Vegas estimates the expected versus actual throughput from RTT measurements and adjusts the congestion window before loss occurs. The paper reports throughput gains over Reno with fewer losses.
- **Relevance:** Vegas is the origin of delay-based adaptive concurrency: a limit is grown or shrunk by comparing observed latency to a baseline minimum. This is the model behind gradient-style concurrency limiters (see the notes below), which could size a CPU inference server's worker or batch concurrency.

---

## (b) Deadline-aware and EDF scheduling, and tail-at-scale

### 6. The Tail at Scale
- **Authors:** Jeffrey Dean, Luiz André Barroso
- **Venue:** Communications of the ACM 56(2), 2013, pp. 74-80
- **Year:** 2013
- **URL:** https://research.google/pubs/pub40801/ (SEARCH)
- **Summary:** The paper argues that rare slow responses dominate the latency of large fan-out services, and it catalogs causes of tail latency and tail-tolerant techniques such as hedged and tied requests, micro-partitioning, and reissuing. Its key claim is that these techniques allow higher utilization without a longer tail.
- **Relevance:** Any CPU inference service that fans out across cores, sockets, or replicas inherits this problem. The paper motivates hedging and load-aware dispatch, both of which trade extra work for a tighter p99.

### 7. Shinjuku: Preemptive Scheduling for µsecond-scale Tail Latency
- **Authors:** Kostis Kaffes, Timothy Chong, Jack Tigar Humphries, Adam Belay, David Mazières, Christos Kozyrakis
- **Venue:** 16th USENIX NSDI, 2019
- **Year:** 2019
- **URL:** https://www.usenix.org/conference/nsdi19/presentation/kaffes (SEARCH)
- **Summary:** Shinjuku preempts long requests every few microseconds so short requests do not queue behind them, using hardware virtualization support to make preemption cheap. The authors report large tail-latency and throughput gains over IX and ZygOS on mixed workloads.
- **Relevance:** Mixed-length request traffic (short classification calls next to long generation calls) suffers head-of-line blocking. Preemption or time-slicing at the worker level is a direct analogue for CPU inference pools, though the 5 microsecond preemption interval is far below what model kernels allow.

### 8. Shenango: Achieving High CPU Efficiency for Latency-sensitive Datacenter Workloads
- **Authors:** Amy Ousterhout, Joshua Fried, Jonathan Behrens, Adam Belay, Hari Balakrishnan
- **Venue:** 16th USENIX NSDI, 2019, pp. 361-378
- **Year:** 2019
- **URL:** https://www.usenix.org/conference/nsdi19/presentation/ousterhout (SEARCH)
- **Summary:** Shenango reallocates cores between applications about every 5 microseconds, using a detection algorithm for congestion and a dedicated IOKernel core. It matches the tail latency of kernel-bypass stacks while letting batch work use the cycles that latency-sensitive applications leave idle.
- **Relevance:** This is the core argument for co-locating latency-critical inference with batch or background work on a shared CPU, which is exactly the multi-tenancy question. It also frames the tradeoff between spare capacity and tail latency that a CPU inference box faces.

### 9. Caladan: Mitigating Interference at Microsecond Timescales
- **Authors:** Joshua Fried, Zhenyuan Ruan, Amy Ousterhout, Adam Belay
- **Venue:** 14th USENIX OSDI, 2020, pp. 281-297
- **Year:** 2020
- **URL:** https://www.usenix.org/conference/osdi20/presentation/fried (SEARCH)
- **Summary:** Caladan detects interference from memory bandwidth use and hyperthread contention by monitoring request processing times, then throttles the best-effort tasks causing it. It keeps strict isolation for the latency-critical application while preserving high CPU utilization as load and interference change.
- **Relevance:** Memory-bandwidth-bound inference kernels (large matrix-vector products) are a classic co-location antagonist. Caladan's detect-and-throttle loop is a model for a CPU inference server that backs off background work when its own latency rises.

### 10. When Idling is Ideal: Optimizing Tail-Latency for Heavy-Tailed Datacenter Workloads with Perséphone
- **Authors:** Demoulin, Fried, Pedisich, Kogias, Loo, Phan, Zhang (surnames from search snippet; first names and ordering UNVERIFIED)
- **Venue:** 28th ACM SOSP, 2021
- **Year:** 2021
- **URL:** https://www.cis.upenn.edu/~linhphan/papers/sosp21-persephone.pdf (SEARCH)
- **Summary:** Perséphone's DARC policy reserves cores for short requests and deliberately leaves some cores idle, which is not work-conserving. The authors report sustaining more load than Shenango and Shinjuku at a target SLO for heavy-tailed workloads.
- **Relevance:** Service-time classes (short vs long) are common in inference, for example prompt length or model variant. Reserving a subset of CPU workers for short requests is a direct design option, and it trades a small amount of utilization for SLO attainment.

---

## (c) Size- and cost-aware scheduling with service-time prediction

### 11. Efficient Interactive LLM Serving with Proxy Model-based Sequence Length Prediction (SSJF)
- **Authors:** Haoran Qiu, Weichao Mao, Archit Patke, Shengkun Cui, Saurabh Jha, Chen Wang, Hubertus Franke, Zbigniew T. Kalbarczyk, Tamer Başar, Ravishankar K. Iyer
- **Venue:** Accepted at AIOps 2024 (arXiv preprint)
- **Year:** 2024
- **URL:** https://arxiv.org/abs/2404.08509 (FETCHED; code at https://github.com/james-qiuhaoran/llm-serving-with-proxy-models)
- **Summary:** A lightweight proxy model predicts each request's output length, and a shortest-job-first style scheduler orders the queue by that prediction. The authors report 30-40% lower average completion time and 2.2-3.6x throughput versus FCFS on production-style traces.
- **Relevance:** Predicting request cost from input features before running the model is the main idea to transfer to CPU inference, where cost can be predicted from input length and model variant. Those cost predictions can be reused for admission decisions.

### 12. S3: Increasing GPU Utilization during Generative Inference for Higher Throughput
- **Authors:** Jin, Wu, Brooks, Wei (surnames from search snippet; first names UNVERIFIED)
- **Venue:** NeurIPS 2023
- **Year:** 2023
- **URL:** https://arxiv.org/abs/2306.06000 (SEARCH; the NeurIPS poster is https://neurips.cc/virtual/2023/poster/69891)
- **Summary:** S3 uses a fine-tuned DistilBERT predictor of output length to size per-request memory allocation, and it preempts and re-predicts requests that exceed their allocation. The authors report up to 6.49x throughput over systems that assume worst-case output length; these are their own numbers.
- **Relevance:** Shows that a small predictor can reduce overprovisioning of a resource that is sized for worst case. On CPUs the analogous resource is KV-cache memory and thread slots, and the same predict-then-reserve pattern applies.

### 13. FastServe: Iteration-Level Preemptive Scheduling for Large Language Model Inference
- **Authors:** Bingyang Wu et al. (first author from URL; full author list UNVERIFIED)
- **Venue:** NSDI 2026 (earlier arXiv preprint 2305.05920, titled "Fast Distributed Inference Serving for Large Language Models")
- **Year:** 2023 (arXiv), 2026 (NSDI)
- **URL:** https://www.usenix.org/conference/nsdi26/presentation/wu-bingyang (SEARCH); arXiv: https://arxiv.org/abs/2305.05920 (SEARCH)
- **Summary:** FastServe applies preemption at the granularity of output tokens and uses a skip-join multi-level feedback queue, so short jobs finish without waiting behind long ones. Reported gains differ across versions and baselines, so the numbers are not directly comparable.
- **Relevance:** A skip-join MLFQ that uses input length to choose the starting queue is a practical SRPT approximation when true service time is unknown. It is GPU-oriented, so the memory-offload part does not transfer, but the queue design does.

---

## (d) CPU inference multi-tenancy and thread oversubscription interference

### 14. Hera: A Heterogeneity-Aware Multi-Tenant Inference Server for Personalized Recommendations
- **Authors:** Yujeong Choi, John Kim, Minsoo Rhu (KAIST)
- **Venue:** arXiv preprint (cs.DC)
- **Year:** 2023
- **URL:** https://arxiv.org/abs/2302.11750 (SEARCH)
- **Summary:** Hera characterizes how co-located recommendation-model workers on a shared multi-socket CPU server interfere at shared resources and push queries past their SLA. It selects which model pairs to co-locate and partitions resources within the node, reporting about 37% higher effective utilization.
- **Relevance:** This is the closest published match to CPU inference multi-tenancy with SLA constraints. Its interference characterization and co-location model are directly reusable for a CPU model server, though its target is recommendation models rather than transformers.

### 15. Rethinking Thread Scheduling under Oversubscription: A User-Space Framework for Coordinating Multi-runtime and Multi-process Workloads
- **Authors:** Aleix Roca, Vicenç Beltran
- **Venue:** arXiv preprint (cs.DC)
- **Year:** 2026 (submitted 28 January 2026)
- **URL:** https://arxiv.org/abs/2601.20435 (FETCHED)
- **Summary:** The paper presents a user-space scheduling framework built on an extended GNU C library and the nOS-V runtime, with a cooperative default policy that switches threads only when they block. It reports up to 2.4x speedups in oversubscribed multi-process workloads, including multi-process LLaMA-3 inference.
- **Relevance:** Directly addresses the thread oversubscription problem when several CPU inference processes share cores, which the Linux fair scheduler handles poorly for latency. Useful as a reference for thread-count policy in a CPU serving stack.

### 16. GDEV-AI: A Generalized Evaluation of Deep Learning Inference Scaling and Architectural Saturation
- **Authors:** Kathiravan Palaniappan (sole author)
- **Venue:** arXiv preprint
- **Year:** 2026 (submitted 18 February 2026, v1)
- **URL:** https://arxiv.org/abs/2602.16858 (FETCHED)
- **Summary:** The paper benchmarks CPU-only ResNet inference across batch sizes on an older Xeon and a newer Xeon 6, showing that a newer chip with matrix acceleration scales further. It reports that running more threads than physical cores causes contention and tail-latency degradation, and it proposes a reproducible benchmark framework for CPU capacity planning.
- **Relevance:** Gives a concrete thread-count-versus-physical-core cliff for CPU inference, which is the measurement a CPU serving config needs. The benchmarking method can be reused as the baseline for oversubscription experiments.

---

## Notes and items not counted in the 15

- **Netflix, "Performance Under Load" (2018):** Eran Landau, William Thurston, Tim Bozarth. Blog post introducing adaptive concurrency limits and the concurrency-limits library. https://netflixtechblog.medium.com/performance-under-load-3e6fa9a60581 (SEARCH). Not a paper. The Gradient2 update rule is not confirmed from primary sources: a third-party Rust crate (tower-acc) and Envoy's documentation give different formulas, so check the repository source at https://github.com/Netflix/concurrency-limits before citing any formula. Envoy's adaptive concurrency filter docs: https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_filters/adaptive_concurrency_filter (SEARCH).
- **Orca (OSDI 2022):** Gyeong-In Yu et al., iteration-level scheduling for transformer serving. https://www.usenix.org/conference/osdi22/presentation/yu (SEARCH). Good background for (c), GPU-centric.
- **Clockwork (OSDI 2020):** Arpan Gujarati et al., "Serving DNNs like Clockwork: Performance Predictability from the Bottom Up." https://www.usenix.org/conference/osdi20/presentation/gujarati (SEARCH). Deterministic latency predictions and SLO-based rejection for DNN serving, GPU-focused; strong candidate if the list expands to 16+.
- **Adaptive LIFO in production:** Uber's 2026 overload post describes FIFO-to-LIFO switching under pressure (https://www.uber.com/blog/from-static-rate-limiting-to-intelligent-load-management/, SEARCH). Not verified in detail.
- **Known gaps:** No paper located that studies thread oversubscription specifically for CPU ML inference with SLO-aware admission control. Hera and GDEV-AI are the nearest matches, and the gap is a good motivation for this project's own experiments.
