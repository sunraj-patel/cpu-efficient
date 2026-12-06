# ML Inference Serving Systems: Literature Notes

Compiled from web search and fetched abstracts (June 2026 cutoff). Items marked **UNVERIFIED** could not be confirmed from a fetched primary source or a search snippet. Feature columns reflect what the abstract, official docs, or search snippet states; "not mentioned" means the source I read did not cover it, not that the system lacks it. Full papers were not read in most cases, so fine-grained mechanisms should be checked against the PDFs before citing.

Legend for feature columns: Y = stated in source read; P = partial or indirect; N = not mentioned in source read; UNVERIFIED = could not check.

## Summary table

| # | System | Venue, year | Hardware (per source) | SLO-aware | Admission ctrl | Batching | Model routing/selection |
|---|---|---|---|---|---|---|---|
| 1 | Clipper | NSDI 2017 | UNVERIFIED | P (latency bounds) | N | Y | Y (adaptive model selection) |
| 2 | TensorFlow-Serving | NIPS 2017 ML Systems workshop (arXiv 2017) | UNVERIFIED | N | N | UNVERIFIED | P (version management) |
| 3 | Clockwork | OSDI 2020 | UNVERIFIED | Y (request-level SLOs) | N | N | N |
| 4 | INFaaS | USENIX ATC 2021 | UNVERIFIED | P (latency objectives) | N | N | Y (model-variant selection) |
| 5 | Nexus | SOSP 2019 | GPU | Y (SLO violation rate evaluated) | UNVERIFIED | UNVERIFIED | UNVERIFIED |
| 6 | Orca | OSDI 2022 | GPU (compared to FasterTransformer) | N | UNVERIFIED | Y (selective batching, iteration-level) | N |
| 7 | AlpaServe | OSDI 2023 | UNVERIFIED | Y (latency constraints) | UNVERIFIED | UNVERIFIED | P (placement and parallelism choice) |
| 8 | MArk | USENIX ATC 2019 | Cloud (AWS), GPU-oriented batching | Y | UNVERIFIED | Y (dynamic batching) | P (VM vs. serverless instances) |
| 9 | Cocktail | NSDI 2022 | UNVERIFIED (cloud VMs) | Y (accuracy and latency targets) | UNVERIFIED | UNVERIFIED | Y (dynamic ensemble selection) |
| 10 | DeepRecSys | ISCA 2020 | CPU (server-class, per summary); GPU UNVERIFIED | Y (latency-bounded throughput) | UNVERIFIED | P (query-size-aware scheduling) | UNVERIFIED |
| 11 | Shepherd | NSDI 2023 | GPU | Y (goodput guarantees) | P (preemption) | Y (model-specific batching) | P (planner groups streams and GPUs) |
| 12 | Tabi | EuroSys 2023 | UNVERIFIED | P (latency reduction) | N | UNVERIFIED | Y (multi-level routing) |
| 13 | NVIDIA Triton | Software (NVIDIA docs) | GPU primary; CPU UNVERIFIED | P (queue policy/timeouts) | UNVERIFIED | Y (dynamic batcher) | UNVERIFIED (ensembles) |
| 14 | ONNX Runtime | Software (onnxruntime.ai) | CPU (threading) | N | N | N | N |
| 15 | OpenVINO Model Server | Software (Intel, docs 2026) | CPU (x86/Xeon), plus GPU and NPU | UNVERIFIED | UNVERIFIED | UNVERIFIED | UNVERIFIED |

---

## 1. Clipper

- **Title:** Clipper: A Low-Latency Online Prediction Serving System
- **Authors:** Daniel Crankshaw, Xin Wang, Giulio Zhou, Michael J. Franklin, Joseph E. Gonzalez, Ion Stoica
- **Venue:** 14th USENIX NSDI (NSDI '17), pp. 613–627, 2017. arXiv:1612.03079
- **URL:** https://usenix.org/conference/nsdi17/technical-sessions/presentation/crankshaw ; https://arxiv.org/abs/1612.03079
- **Summary:** A general-purpose prediction serving layer that sits between applications and ML frameworks. It reduces latency and raises throughput through caching, batching, and adaptive model selection, without changing the underlying frameworks.
- **Target:** UNVERIFIED (abstract does not state CPU or GPU).
- **Features:** Batching: Y. Model selection: Y (adaptive model selection). SLO-aware: P (targets bounded latency, reported under 20 ms in the search summary; no explicit SLO scheduler identified). Admission control: N.

## 2. TensorFlow-Serving

- **Title:** TensorFlow-Serving: Flexible, High-Performance ML Serving
- **Authors:** Christopher Olston and eight co-authors (Google)
- **Venue:** arXiv:1712.06139 (Dec 2017); presented at the NIPS 2017 Workshop on ML Systems. Full author list UNVERIFIED beyond the first author.
- **URL:** https://arxiv.org/abs/1712.06139 ; https://research.google/pubs/pub46801/
- **Summary:** A production serving system for ML models built as a C++ library with an assembled server and a hosting layer, designed to be largely model-type agnostic. The paper describes it as Google's production serving system and compares it with Clipper.
- **Target:** UNVERIFIED (CPU/GPU not confirmed in sources read).
- **Features:** SLO-aware: N. Admission control: N. Batching: UNVERIFIED. Routing: P (multi-version serving; not verified in detail).

## 3. Clockwork

- **Title:** Serving DNNs like Clockwork: Performance Predictability from the Bottom Up
  (Note: the title "Clockwork: Milliseconds-Scale Model Serving" that was requested is not the published title.)
- **Authors:** Arpan Gujarati, Reza Karimi, Safya Alzayat, Wei Hao, Antoine Kaufmann, Ymir Vigfusson, Jonathan Mace
- **Venue:** 14th USENIX OSDI (OSDI '20), 2020. arXiv:2006.02464. Distinguished Artifact Award per search summary.
- **URL:** https://www.usenix.org/conference/osdi20/presentation/gujarati ; https://arxiv.org/abs/2006.02464
- **Summary:** A fully distributed serving system built on the observation that DNN inference execution times are highly deterministic, so tail latency can be controlled by predictable scheduling. The abstract reports supporting thousands of models while meeting 100 ms latency targets for about 99.997% of requests (the search summary gave 99.9999%; the fetched abstract is the one cited here).
- **Target:** Not stated in the abstract (UNVERIFIED).
- **Features:** SLO-aware: Y (request-level SLOs, predictable execution). Admission control: N. Batching: N. Routing: P ("fully distributed" design; routing details not verified).

## 4. INFaaS

- **Title:** INFaaS: Automated Model-less Inference Serving
  (Note: the 2019 arXiv preprint 1905.13348 used the title "INFaaS: A Model-less and Managed Inference Serving System.")
- **Authors:** Francisco Romero, Qian Li, Neeraja J. Yadwadkar, Christos Kozyrakis (Stanford)
- **Venue:** USENIX ATC 2021, pp. 397–411. Best Paper award per search summary.
- **URL:** https://www.usenix.org/conference/atc21/presentation/romero
- **Summary:** Users register trained models and state performance, accuracy, or cost goals per query; the system chooses the model variant, hardware, and autoscaling actions. The abstract reports up to 21.6x cost savings on AWS EC2 (the arXiv preprint reports larger figures).
- **Target:** Not stated; refers generally to hardware platforms (UNVERIFIED).
- **Features:** SLO-aware: P (latency objectives; mechanism not detailed in abstract). Admission control: N. Batching: N. Model routing: Y (model-variant selection).

## 5. Nexus

- **Title:** Nexus: A GPU Cluster Engine for Accelerating DNN-Based Video Analysis
- **Authors:** Haichen Shen, Lequn Chen, Yuchen Jin, Liangyu Zhao, Bingyu Kong, Matthai Philipose, Arvind Krishnamurthy, Ravi Sundaram
- **Venue:** 27th ACM SOSP (SOSP '19), pp. 322–337, 2019. DOI 10.1145/3341301.3359658
- **URL:** https://www.microsoft.com/en-us/research/publication/nexus-a-gpu-cluster-engine-for-accelerating-dnn-based-video-analysis/ ; code: https://github.com/uwsampl/nexus
- **Summary:** A serving system for DNNs on GPU clusters, targeting video analysis workloads. The evaluation reports SLO violations on 0.27% of requests on a 100-GPU cluster and a long-running deployment within 84% of optimal utilization.
- **Target:** GPU.
- **Features:** SLO-aware: Y (SLO violation rate is the evaluation metric). Admission control: UNVERIFIED. Batching: UNVERIFIED in detail. Routing: UNVERIFIED.

## 6. Orca

- **Title:** Orca: A Distributed Serving System for Transformer-Based Generative Models
- **Authors:** Gyeong-In Yu, Joo Seong Jeong, Geon-Woo Kim, Soojeong Kim, Byung-Gon Chun
- **Venue:** 16th USENIX OSDI (OSDI '22), pp. 521–538, 2022
- **URL:** https://www.usenix.org/conference/osdi22/presentation/yu
- **Summary:** Schedules generative Transformer inference at iteration (token) granularity rather than per request, and introduces selective batching so that only the Transformer operations that can be batched across requests are batched. Evaluated on GPT-3 models up to 175B parameters, with a reported 36.9x throughput gain over NVIDIA FasterTransformer at equal latency for the 175B model.
- **Target:** GPU (the comparison baseline is a GPU library; the paper's hardware details were not checked further).
- **Features:** SLO-aware: N (latency is reported, no SLO scheduler identified). Admission control: UNVERIFIED. Batching: Y (iteration-level scheduling with selective batching). Routing: N.

## 7. AlpaServe

- **Title:** AlpaServe: Statistical Multiplexing with Model Parallelism for Deep Learning Serving
- **Authors:** Zhuohan Li and co-authors (UC Berkeley, Peking University, UPenn, Stanford, Google, UC San Diego per search summary). Full list UNVERIFIED.
- **Venue:** 17th USENIX OSDI (OSDI '23), pp. 663–679, 2023. arXiv:2302.11665
- **URL:** https://www.usenix.org/conference/osdi23/presentation/li-zhouhan ; https://arxiv.org/abs/2302.11665
- **Summary:** Uses model parallelism to pool devices across several models, even when each model fits on one device, and chooses a placement and parallelization plan to absorb bursty traffic. The authors report serving up to 10x higher request rates or 6x more burstiness while keeping over 99% of requests within latency constraints.
- **Target:** UNVERIFIED (accelerator type not confirmed in sources read).
- **Features:** SLO-aware: Y (latency constraints). Admission control: UNVERIFIED. Batching: UNVERIFIED. Routing: P (placement and parallelism selection across devices).

## 8. MArk

- **Title:** MArk: Exploiting Cloud Services for Cost-Effective, SLO-Aware Machine Learning Inference Serving
- **Authors:** Chengliang Zhang, Minchen Yu, Wei Wang (HKUST), Feng Yan (University of Nevada, Reno)
- **Venue:** USENIX ATC 2019, pp. 1049–1062
- **URL:** https://www.usenix.org/conference/atc19/presentation/zhang-chengliang ; code: https://github.com/marcoszh/MArk-Project
- **Summary:** A serving system on AWS that meets latency SLOs at low cost by combining dynamic batching, predictive autoscaling, and serverless instances for unpredictable spikes. The paper reports up to 7.8x cost reduction against Amazon SageMaker with comparable or lower latency.
- **Target:** Cloud (AWS); the paper's batching is described as making efficient use of GPUs (per search summary).
- **Features:** SLO-aware: Y. Admission control: UNVERIFIED. Batching: Y. Routing: P (VM instances vs. serverless instances for load spikes).

## 9. Cocktail

- **Title:** Cocktail: A Multidimensional Optimization for Model Serving in Cloud
  (Note: the 2021 arXiv version is titled "Cocktail: Leveraging Ensemble Learning for Optimized Model Serving in Public Cloud," arXiv:2106.05345.)
- **Authors:** Jashwant Raj Gunasekaran and five co-authors (Penn State). Full list UNVERIFIED.
- **Venue:** 19th USENIX NSDI (NSDI '22), pp. 1041–1057, 2022
- **URL:** https://www.usenix.org/conference/nsdi22/presentation/gunasekaran ; https://arxiv.org/abs/2106.05345
- **Summary:** An ensemble-based serving framework that dynamically selects which models to include so the ensemble meets accuracy and latency targets at lower cost, and uses transient cloud VMs to reduce deployment cost. Reported results on AWS EC2 include 1.45x lower cost, 2x lower latency, and target accuracy for up to 96% of requests.
- **Target:** Cloud VMs; CPU vs. GPU UNVERIFIED.
- **Features:** SLO-aware: Y (accuracy and latency targets). Admission control: UNVERIFIED. Batching: UNVERIFIED. Routing: Y (dynamic ensemble model selection).

## 10. DeepRecSys

- **Title:** DeepRecSys: A System for Optimizing End-To-End At-scale Neural Recommendation Inference
- **Authors:** Udit Gupta and co-authors (Harvard, Facebook/Meta, and others). Full list UNVERIFIED.
- **Venue:** 47th ACM/IEEE ISCA 2020. arXiv:2001.02772 (January 2020)
- **URL:** https://arxiv.org/abs/2001.02772 ; code: https://github.com/harvard-acc/DeepRecSys
- **Summary:** Introduces DeepRecInfra (an end-to-end recommendation inference testbed) and DeepRecSched, a scheduler that maximizes latency-bounded throughput by accounting for query size, arrival pattern, model architecture, and hardware. The authors report doubled throughput across eight industry-representative models and over 30% latency reduction in a production deployment.
- **Target:** CPU (server-class CPUs per summary); GPU or accelerator support UNVERIFIED.
- **Features:** SLO-aware: Y (latency-bounded throughput). Admission control: UNVERIFIED. Batching: P (query-size-aware scheduling/splitting; exact mechanism not checked). Routing: UNVERIFIED.

## 11. Shepherd

- **Title:** SHEPHERD: Serving DNNs in the Wild
- **Authors:** Hong Zhang (University of Waterloo), Yupeng Tang and Anurag Khandelwal (Yale), Ion Stoica (UC Berkeley)
- **Venue:** 20th USENIX NSDI (NSDI '23), pp. 787–808, 2023
- **URL:** https://www.usenix.org/conference/nsdi23/presentation/zhang-hong
- **Summary:** Splits serving into a periodic planning phase (HERD groups request streams, models, and GPUs into serving groups, exploiting aggregate predictability) and an online phase that uses preemption and model-specific batching to guarantee goodput under unpredictable load. The authors report up to 18.1x higher goodput and 1.8x better utilization on production workloads.
- **Target:** GPU.
- **Features:** SLO-aware: Y (goodput guarantees). Admission control: P (preemption-based; not confirmed as admission control). Batching: Y (model-specific batching). Routing: P (planner assigns streams and models to GPU groups).

## 12. Tabi

- **Title:** Tabi: An Efficient Multi-Level Inference System for Large Language Models
- **Authors:** Yiding Wang, Kai Chen, Haisheng Tan, Kun Guo
- **Venue:** EuroSys 2023 (Rome). DOI 10.1145/3552326.3587438
- **URL:** https://cse.hkust.edu.hk/~kaichen/papers/tabi-eurosys23.pdf
- **Summary:** Routes each query first to a smaller model and escalates to a larger model only when calibrated confidence is low, reducing latency for queries that the small model can answer. The search summary says it targets discriminative models rather than generative LLMs, which conflicts with the LLM in the title; the PDF was not read to resolve this.
- **Target:** UNVERIFIED.
- **Features:** SLO-aware: P (latency reduction). Admission control: N. Batching: UNVERIFIED. Routing: Y (multi-level cascade routing).

## 13. NVIDIA Triton Inference Server

- **Title:** NVIDIA Triton Inference Server (user guide; dynamic batcher and model configuration)
- **Authors:** NVIDIA (software; no paper identified in this search)
- **Venue:** Software documentation. No peer-reviewed paper identified.
- **URL:** https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/model_configuration.html ; https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/tutorials/Conceptual_Guide/Part_2-improving_resource_utilization/README.html
- **Summary:** A multi-framework inference server with a per-model dynamic batcher configured via `preferred_batch_size` and `max_queue_delay_microseconds`, and per-model schedulers. The docs also describe priority levels and queue policies in archived versions.
- **Target:** GPU primary (CPU backends exist per general knowledge; not verified in sources read).
- **Features:** SLO-aware: P (queue timeouts and priority levels in archived docs). Admission control: UNVERIFIED. Batching: Y (dynamic batcher). Routing: UNVERIFIED (ensemble models not checked).

## 14. ONNX Runtime (CPU threading)

- **Title:** ONNX Runtime thread management (performance tuning documentation)
- **Authors:** Microsoft ONNX Runtime team (documentation; no paper identified)
- **Venue:** Software documentation
- **URL:** https://onnxruntime.ai/docs/performance/tune-performance/threading.html
- **Summary:** Documents intra-op threads (parallelism within an operator, default equal to physical cores), inter-op threads (parallelism across graph nodes, used only in parallel execution mode), global thread pools via `ThreadingOptions`, and spinning control. This is an inference runtime, not a serving system.
- **Target:** CPU.
- **Features:** SLO-aware: N. Admission control: N. Batching: N. Routing: N. Note: the docs and a third-party FAQ disagree on the default `inter_op_num_threads`; check the docs for the release in use.

## 15. OpenVINO Model Server (OVMS)

- **Title:** OpenVINO Model Server
- **Authors:** Intel OpenVINO team (documentation; author list UNVERIFIED)
- **Venue:** Software (open source, GitHub releases and Docker images); docs at docs.openvino.ai/2026
- **URL:** https://docs.openvino.ai/2026/model-server/ovms_what_is_openvino_model_server.html ; https://github.com/openvinotoolkit/model_server
- **Summary:** A model-serving server that uses OpenVINO for inference and exposes TensorFlow-Serving- and KServe-compatible APIs, with an OpenAI-compatible endpoint for generative workloads. The Docker image `openvino/model_server:latest` is the CPU build; a `-gpu` tag covers GPU and NPU.
- **Target:** CPU (x86, including Xeon), with GPU and NPU options.
- **Features:** SLO-aware: UNVERIFIED. Admission control: UNVERIFIED. Batching: UNVERIFIED (not confirmed from the snippet). Routing: UNVERIFIED. Recommend reading the docs' configuration pages before relying on these.

---

## Excluded or partially checked items

These were requested but left out to stay within the 12–15 item limit. Basic facts were checked from search results.

- **TorchServe** (github.com/pytorch/serve; https://docs.pytorch.org/serve/batch_inference_with_ts.html): batching added in 0.4.1, configured by batch size and max batch delay. Target: CPU or GPU (UNVERIFIED). SLO-aware and admission control not identified.
- **Ray Serve** (https://docs.ray.io/en/latest/serve): `@serve.batch` dynamic batching and per-deployment autoscaling (`target_ongoing_requests`). Framework, not tied to one accelerator (UNVERIFIED). No admission control identified.
- **BentoML** (https://docs.bentoml.com/en/latest/get-started/adaptive-batching.html): adaptive batching with `max_batch_size` and `max_latency_ms`; disabled by default. Older docs describe HTTP 503 when the latency target cannot be met, which is a form of load shedding. The current-docs behavior was not verified.
- **NeuralMagic DeepSparse**: the community versions were deprecated on June 2, 2025 after the Red Hat acquisition, according to a notice in search results. Batch size is set at engine compile time. Thread configuration was not verified. Recommend not using it as a current baseline without checking that notice.
- **SOLOv2** (arXiv:2003.10152, NeurIPS 2020): an instance-segmentation model, not a serving system. It is not a serving paper and should not be listed as one. The NeurIPS title is "SOLOv2: Dynamic and Fast Instance Segmentation"; the arXiv title is "SOLOv2: Dynamic, Faster and Stronger."

## Verification notes

- Titles or details that differ from the request: Clockwork (title above), INFaaS (arXiv title differs), MArk (SLO-Aware, not SLO-Assured), Cocktail (arXiv title differs), SOLOv2 (not a serving system).
- Conflicting numbers: Clockwork 99.997% (abstract) vs. 99.9999% (search summary); INFaaS cost figures differ between the ATC paper and the 2019 preprint.
- Author lists were verified only for the first author or partial lists where noted; full author lists for AlpaServe, DeepRecSys, and Cocktail should be confirmed from the venue pages.
- Hardware targets for Clipper, TensorFlow-Serving, Clockwork, INFaaS, AlpaServe, Tabi, and OpenVINO are marked UNVERIFIED because the fetched abstracts or snippets did not state them. Confirm from the PDFs before using these in a comparison.
