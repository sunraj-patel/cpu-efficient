# Literature verification: novelty search, reference check, journal metrics

Prepared 2026-12-07 from web search and fetch only. No local computation, no git, no other files touched. Items marked UNVERIFIED were not confirmed against a primary page. Several primary sites (ACM DL, SCImago, ScienceDirect, Springer and Scopus logins, Resurchify, Wiley, dblp) returned HTTP 403, a login redirect, or a bot-block page, so parts of B and C rest on secondary sources. Crossref API lookups were the most reliable route for DOIs and venues.

---

## PART A. Novelty search

Queries run (about 16 web searches plus targeted fetches): deadline-aware scheduling CPU inference EDF; early rejection of requests predicted to miss deadline; admission control ML inference SLO goodput CPU; ONNX Runtime thread oversubscription; EDF inference tail latency; online per-model latency prediction for SLO scheduling; thread/core budgeting for PyTorch CPU concurrent serving; goodput and dropping requests that will miss deadline; Clockwork deadline drop; SLO-aware CPU scheduler with cost model; CPU-side recommendation inference SLA scheduling (DeepRecSys, Hercules); Swayam admission/autoscaling; Orloj dynamic-DNN deadline serving; plus paper-specific lookups.

### Relevant hits

| # | Work (authors, title, URL) | Year / venue | Overlap with our design (online cost model + EDF + predicted early expiry + core-token thread budget, CPU) |
|---|---|---|---|
| 1 | Gupta, Hsia, Saraph, Wang, Reagen, Wei, Lee, Brooks, Wu, "DeepRecSys: A System for Optimizing End-To-End At-scale Neural Recommendation Inference", https://arxiv.org/abs/2001.02772 | arXiv 2020; ISCA 2020 per secondary search snippet (not on the arXiv page) | Scheduler for CPU and GPU recommendation inference that picks request-level vs batch-level parallelism and per-query batch splits to maximize latency-bounded throughput (SLA). Overlaps (iii) on CPU and (iv). Does not use an online cost model for admission, EDF, or early rejection, as far as the excerpts show. This is the closest CPU-side SLA scheduler found. |
| 2 | Ke, Gupta, Hempstead, Wu, Lee, Zhang, "Hercules: Heterogeneity-Aware Inference Serving for At-Scale Personalized Recommendation", https://arxiv.org/abs/2203.07424 | arXiv 2022 | SLA-aware scheduling exploiting batching and co-location on multicore CPUs and accelerators for tail-latency guarantees. Overlaps (iii) and (iv). No EDF or admission. |
| 3 | Bhardwaj, Phanishayee, Narayanan, Tarta, Stutsman, "Packrat: Automatic Reconfiguration for Latency Minimization in CPU-based DNN Serving", https://arxiv.org/abs/2311.18174 | arXiv Nov 2023 | CPU DNN serving. Chooses instance count, threads per instance and batch split per model, as a TorchServe extension with online reconfiguration. Overlaps (iii) strongly. No deadlines, admission or early rejection. |
| 4 | Gujarati, Elnikety, He, McKinley, Brandenburg, "Swayam: Distributed Autoscaling to Meet SLAs of Machine Learning Inference Services with Resource Efficiency", https://www.microsoft.com/en-us/research/?p=476721 | Middleware 2017 | Model-based autoscaling for response-time SLAs of ML inference services, with a distributed protocol at frontends. Overlaps (ii) (per-model model used for provisioning) and (iv). Provisions backends, not thread budgets; no EDF or per-request early drop. |
| 5 | Gujarati, Karimi, Alzayat, Hao, Kaufmann, Vigfusson, Mace, "Serving DNNs like Clockwork: Performance Predictability from the Bottom Up", https://arxiv.org/abs/2006.02464 | OSDI 2020 (confirmed in arXiv comments) | Central controller plans each request against predictable per-model execution times and aborts requests that cannot follow the plan. Overlaps (i), (ii), (iv). GPU workers; no CPU thread budgeting. Closest on the deadline/planning side. |
| 6 | Yu, Qiu, Jin, Chowdhury, "Orloj: Predictably Serving Unpredictable DNNs", https://arxiv.org/abs/2209.00159 | arXiv Aug 2022 (preprint) | Serving for dynamic DNNs whose execution time depends on input; deadline-ordered queues with execution-time prediction, builds on Clockwork. Overlaps (i) and (ii). GPU-side evaluation; not checked in detail. |
| 7 | Zhao, Hu, Chen, Ji, Yang, Zhang, Zhao, Li, Liu, Qu, Wang, "PARD: Enhancing Goodput for Inference Pipeline via ProActive Request Dropping", https://arxiv.org/abs/2602.08747 | EuroSys 2026 (per the arXiv page) | Proactive dropping using remaining latency budget and workload intensity, goodput metric. Overlaps (i) and (iv) and early drop. Evaluated on a cluster of 64 GPUs, so not CPU. |
| 8 | Razavi, Ghafouri, Mühlhäuser, Jamshidi, Wang, "Sponge: Inference Serving with Dynamic SLOs Using In-Place Vertical Scaling", https://arxiv.org/abs/2404.00704 | arXiv Mar 2024 | Models latency vs batch vs CPU allocation for dynamic per-request SLOs. Overlaps (ii) (cost model) and CPU sizing. Uses in-place vertical scaling, not thread budgets; no EDF. |
| 9 | "EdgeServing" deadline-aware multi-DNN scheduler, https://arxiv.org/abs/2605.05527 | arXiv 2026 preprint | Per-request deadlines; offline profiles plus runtime choice of model, early-exit and batch to meet the deadline. Overlaps (i), (ii). GPU/edge; only abstract-level reading. |
| 10 | Strait, deadline satisfaction for dual-priority inference, https://arxiv.org/abs/2604.28175 | arXiv 2026 | Interference-aware latency prediction to decide whether a batch misses its deadline. Overlaps (i), (ii). GPU; only search snippets read. |
| 11 | SHEPHERD, goodput under workload unpredictability | NSDI (year and authors UNVERIFIED) | Planning plus online serving with preemption for goodput. Overlaps (i), (iv). GPU. Seen only via a search snippet. |
| 12 | Scorpio, https://arxiv.org/abs/2505.23022; "Revisiting SLO and Goodput Metrics in LLM Serving", https://arxiv.org/abs/2410.14257 | arXiv 2024-2025 | Admission gating for heterogeneous SLOs; critique of goodput definitions. Overlaps (iv) and admission. LLM serving, not CPU. |
| 13 | Caladan (Fried, Ruan, Ousterhout, Belay, OSDI 2020) and Shenango (Ousterhout, Fried, Behrens, Belay, Balakrishnan, NSDI 2019) | 2020 / 2019 | Microsecond core reallocation by a dedicated scheduler core. Overlaps the core-budget idea at the OS/runtime level. Not inference; no model cost prediction. |
| 14 | Demoulin et al., Perséphone / DARC (SOSP 2021) | SOSP 2021 | Reserves cores for short requests, non-work-conserving. Overlaps the core-reservation idea. Not inference. |
| 15 | Crankshaw et al., Clipper (NSDI 2017) | NSDI 2017 | Per-model adaptive batching against latency targets on CPU/GPU frameworks. Loose overlap with (ii). No EDF, no drop. |
| 16 | Practice evidence for (iii): Vespa blog on ONNX Runtime default intra-op threads (capping to 1 reduced contention), PyTorch CPU threading docs, PyTorch forum report on collapse under concurrency, Arm learning path | blogs and docs | Shows the thread oversubscription problem is real. Not a serving-system paper with a deadline policy. The forum numbers are unverified user reports. |

Informal DEV Community posts on rejecting jobs whose estimated service time exceeds remaining slack exist but are not peer-reviewed; not counted as prior work.

Search gaps: no hit used EDF over CPU inference requests with a per-model cost model that drives early expiry, and no hit combined that with a core-token budget. The searches were web-engine results (first page per query), and ACM DL and USENIX full text were not checked for every candidate.

### Verdict

I did not find prior work that makes the full combination non-novel. Each component has precedent, though:
- EDF or deadline ordering in inference serving: Clockwork, Orloj, SHEPHERD, EdgeServing, Strait (all GPU).
- Online or predictive latency and cost models: Clockwork, Swayam, Sponge, EdgeServing, Strait.
- CPU thread/batch/core budgeting for SLA inference: DeepRecSys, Packrat, Hercules; core-reallocation systems Caladan and Shenango for CPU.
- Goodput and dropping for goodput: PARD, SHEPHERD, LLM goodput papers.

DeepRecSys and Packrat are the strongest threats on the CPU side, because both already tie thread/batch configuration to a latency target. The defensible novelty claim is the combination on CPU inference: a per-model online cost model that feeds EDF admission with predicted early expiry, and a core-token budget tied to that model. Cite DeepRecSys, Packrat, Clockwork and PARD and compare against them directly.

Closest 3 papers:
1. Gupta et al., DeepRecSys, arXiv 2001.02772 (SLA-aware CPU/GPU recommendation inference scheduler; batch and request parallelism).
2. Bhardwaj et al., Packrat, arXiv 2311.18174 (CPU thread and instance configuration for DNN serving).
3. Gujarati et al., Clockwork, OSDI 2020 (deadline-driven planning with predictable execution times and dropping).
Honorable mentions: Sponge (arXiv 2404.00704, CPU cost model) and PARD (arXiv 2602.08747, proactive dropping; GPU).

---

## PART B. Reference verification

Status key: CONFIRMED = read on the primary page or a Crossref/arXiv record; CONFIRMED (secondary) = read on a PDF or indexing record, not the publisher page; UNVERIFIED = not confirmed.

### B1. Breakwater: CONFIRMED (USENIX page)
- Title: Overload Control for µs-scale RPCs with Breakwater
- Authors: Inho Cho and Ahmed Saeed and Joshua Fried and Seo Jin Park and Mohammad Alizadeh and Adam Belay
- Venue: 14th USENIX OSDI '20, pp. 299–314, 2020
- Description: server-side overload control that issues credits from queueing delay, with active queue management under bursts, for µs-scale RPCs.
- BibTeX: `@inproceedings{cho2020breakwater, title={Overload Control for {\textmu}s-scale RPCs with Breakwater}, author={Cho, Inho and Saeed, Ahmed and Fried, Joshua and Park, Seo Jin and Alizadeh, Mohammad and Belay, Adam}, booktitle={OSDI}, pages={299--314}, year={2020}}`

### B2. Persephone / DARC: CONFIRMED (Crossref, DOI 10.1145/3477132.3483571)
- Title: When Idling is Ideal: Optimizing Tail-Latency for Heavy-Tailed Datacenter Workloads with Perséphone
- Authors: Henri Maxime Demoulin, Joshua Fried, Isaac Pedisich, Marios Kogias, Boon Thau Loo, Linh Thi Xuan Phan, Irene Zhang
- Venue: Proceedings of the ACM SIGOPS 28th SOSP '21, pp. 621–637, 2021
- Description: kernel-bypass scheduler whose DARC policy reserves cores for short requests and is deliberately non-work-conserving.
- Note: an NSF PAR record carries a "Highly-Dispersed" title variant. Use the "Heavy-Tailed" title for the published version.
- BibTeX: `@inproceedings{demoulin2021idling, title={When Idling is Ideal: Optimizing Tail-Latency for Heavy-Tailed Datacenter Workloads with Perséphone}, author={Demoulin, Henri Maxime and Fried, Joshua and Pedisich, Isaac and Kogias, Marios and Loo, Boon Thau and Phan, Linh Thi Xuan and Zhang, Irene}, booktitle={SOSP}, pages={621--637}, year={2021}, doi={10.1145/3477132.3483571}}`

### B3. Shinjuku: CONFIRMED (USENIX page)
- Title: Shinjuku: Preemptive Scheduling for μsecond-scale Tail Latency
- Authors: Kostis Kaffes and Timothy Chong and Jack Tigar Humphries and Adam Belay and David Mazières and Christos Kozyrakis
- Venue: 16th USENIX NSDI '19, pp. 345–360, 2019
- Description: centralized preemptive scheduler that preempts long requests at µs granularity so short requests do not wait behind heavy-tailed ones.
- BibTeX: `@inproceedings{kaffes2019shinjuku, title={Shinjuku: Preemptive Scheduling for {$\mu$}second-scale Tail Latency}, author={Kaffes, Kostis and Chong, Timothy and Humphries, Jack Tigar and Belay, Adam and Mazi{\`e}res, David and Kozyrakis, Christos}, booktitle={NSDI}, pages={345--360}, year={2019}}`

### B4. Shenango: CONFIRMED (USENIX page)
- Title: Shenango: Achieving High CPU Efficiency for Latency-sensitive Datacenter Workloads
- Authors: Amy Ousterhout and Joshua Fried and Jonathan Behrens and Adam Belay and Hari Balakrishnan
- Venue: NSDI '19, pp. 361–378, 2019
- Description: reallocates cores across applications about every 5 µs using a dedicated IOKernel core, so batch work uses cycles that latency-sensitive apps leave idle.
- Correction: the title is about CPU efficiency and core reallocation, not load balancing.
- BibTeX: `@inproceedings{ousterhout2019shenango, title={Shenango: Achieving High CPU Efficiency for Latency-sensitive Datacenter Workloads}, author={Ousterhout, Amy and Fried, Joshua and Behrens, Jonathan and Belay, Adam and Balakrishnan, Hari}, booktitle={NSDI}, pages={361--378}, year={2019}}`

### B5. Caladan: CONFIRMED (USENIX page)
- Title: Caladan: Mitigating Interference at Microsecond Timescales
- Authors: Joshua Fried and Zhenyuan Ruan and Amy Ousterhout and Adam Belay
- Venue: OSDI '20, pp. 281–297, 2020
- Description: interference-aware CPU scheduler that reallocates cores in microseconds from control signals (hyperthreads, memory bandwidth, LLC), instead of static partitioning.
- Correction: use the title above; there is no "Core Allocation" subtitle.
- BibTeX: `@inproceedings{fried2020caladan, title={Caladan: Mitigating Interference at Microsecond Timescales}, author={Fried, Joshua and Ruan, Zhenyuan and Ousterhout, Amy and Belay, Adam}, booktitle={OSDI}, pages={281--297}, year={2020}}`

### B6. S3 (Jin et al., NeurIPS 2023): CONFIRMED title/authors (arXiv); venue CONFIRMED (secondary)
- Title: S$^{3}$: Increasing GPU Utilization during Generative Inference for Higher Throughput (arXiv:2306.06000, June 2023)
- Authors: Yunho Jin, Chun-Feng Wu, David Brooks, Gu-Yeon Wei
- Venue: NeurIPS 2023 per a search snippet (arXiv page does not state it).
- Correction: this is an LLM output-length prediction paper for KV-cache memory on GPUs. It is not multi-model CPU serving or an SLO scheduler, so it is not prior work for deadline scheduling.
- BibTeX: `@inproceedings{jin2023s3, title={S{$^3$}: Increasing GPU Utilization during Generative Inference for Higher Throughput}, author={Jin, Yunho and Wu, Chun-Feng and Brooks, David and Wei, Gu-Yeon}, booktitle={Advances in Neural Information Processing Systems (NeurIPS)}, year={2023}}`

### B7. Hera (Choi, Kim, Rhu): authors CONFIRMED (arXiv); venue UNVERIFIED
- Title: Hera: A Heterogeneity-Aware Multi-Tenant Inference Server for Personalized Recommendations
- Authors: Yujeong Choi, John Kim, Minsoo Rhu (KAIST, per the search summary)
- Source: arXiv:2302.11750, 23 Feb 2023. The arXiv page lists no journal ref.
- Venue: UNVERIFIED. I believe it appeared at HPCA 2023 but did not confirm it.
- Description: co-locates multi-tenant recommendation models to raise machine utilization (abstract summary: about 37% higher effective utilization, 26% fewer servers).
- Correction: this is recommendation inference, not CPU DNN serving.

### B8. TCP Vegas (Brakmo & Peterson 1995): CONFIRMED (title, venue, pages from indexing record and PDF copy); first names from memory
- Title: TCP Vegas: End-to-End Congestion Avoidance on a Global Internet
- Authors: Lawrence S. Brakmo and Larry L. Peterson
- Venue: IEEE Journal on Selected Areas in Communications 13(8), Oct 1995, pp. 1465–1480
- BibTeX: `@article{brakmo1995vegas, title={TCP Vegas: End-to-End Congestion Avoidance on a Global Internet}, author={Brakmo, Lawrence S. and Peterson, Larry L.}, journal={IEEE Journal on Selected Areas in Communications}, volume={13}, number={8}, pages={1465--1480}, year={1995}}`

### B9. CoDel (Nichols & Jacobson, CACM 2012): CONFIRMED (Crossref)
- Title: Controlling Queue Delay
- Authors: Kathleen Nichols and Van Jacobson
- Venue: Communications of the ACM 55(7), 2012, pp. 42–50, DOI 10.1145/2209249.2209264
- Note: a second article with the same title is in ACM Queue 10(5), 2012, pp. 20–34, DOI 10.1145/2208917.2209336. The PDF copy on a university course site carries the Queue DOI, so do not cite that DOI as the CACM item.
- Related standard: RFC 8289.
- BibTeX: `@article{nichols2012codel, title={Controlling Queue Delay}, author={Nichols, Kathleen and Jacobson, Van}, journal={Communications of the ACM}, volume={55}, number={7}, pages={42--50}, year={2012}, doi={10.1145/2209249.2209264}}`

### B10. "Fail at Scale" (Maurer): CONFIRMED for CACM; ACM Queue version UNVERIFIED
- Title: Fail at Scale: Reliability in the Face of Rapid Change
- Author: Ben Maurer
- Venue (CONFIRMED, Crossref): Communications of the ACM 58(11), 2015, pp. 44–49, DOI 10.1145/2814330
- ACM Queue version: a Queue page exists under the May/June issue; volume and issue numbers UNVERIFIED (my earlier "vol. 13, no. 5" came from memory and is dropped).
- Description: Facebook reliability essay; its overload section describes a CoDel-style adaptive queue control that drops based on sojourn time.
- BibTeX (CACM): `@article{maurer2015fail, title={Fail at Scale: Reliability in the Face of Rapid Change}, author={Maurer, Ben}, journal={Communications of the ACM}, volume={58}, number={11}, pages={44--49}, year={2015}, doi={10.1145/2814330}}`

### B11. DAGOR (SoCC 2018): CONFIRMED (publisher-linked page); DOI UNVERIFIED
- Title: Overload Control for Scaling WeChat Microservices
- Authors: Hao Zhou, Ming Chen, Qian Lin, Yong Wang, Xiaobin She, Sifan Liu, Rui Gu, Beng Chin Ooi, Junfeng Yang
- Venue: 9th ACM Symposium on Cloud Computing (SoCC '18), pp. 149–161, Oct 2018
- Description: priority-based admission control driven by request queuing time, coordinated across microservices.
- BibTeX: `@inproceedings{zhou2018dagor, title={Overload Control for Scaling WeChat Microservices}, author={Zhou, Hao and Chen, Ming and Lin, Qian and Wang, Yong and She, Xiaobin and Liu, Sifan and Gu, Rui and Ooi, Beng Chin and Yang, Junfeng}, booktitle={SoCC}, pages={149--161}, year={2018}}` (DOI UNVERIFIED; the Crossref lookup I tried returned a different paper, Charon, so it is not the DAGOR DOI)

### B12. Clockwork (OSDI 2020): CONFIRMED (OSDI page and arXiv comments)
- Title: Serving DNNs like Clockwork: Performance Predictability from the Bottom Up
- Authors: Arpan Gujarati, Reza Karimi, Safya Alzayat, Wei Hao, Antoine Kaufmann, Ymir Vigfusson, Jonathan Mace
- Venue: 14th USENIX OSDI '20, pp. 443–462, 2020
- BibTeX: `@inproceedings{gujarati2020clockwork, title={Serving DNNs like Clockwork: Performance Predictability from the Bottom Up}, author={Gujarati, Arpan and Karimi, Reza and Alzayat, Safya and Hao, Wei and Kaufmann, Antoine and Vigfusson, Ymir and Mace, Jonathan}, booktitle={OSDI}, pages={443--462}, year={2020}}`

### B13. Clipper (NSDI 2017): CONFIRMED (USENIX page); one spelling flagged
- Title: Clipper: A Low-Latency Online Prediction Serving System
- Authors: Daniel Crankshaw, Xin Wang, Giulio Zhou, Michael J. Franklin, Joseph E. Gonzalez, Ion Stoica. The USENIX page prints "Guilio Zhou"; I believe the correct spelling is Giulio but did not check the PDF.
- Venue: 14th USENIX NSDI '17, pp. 613–627, 2017
- BibTeX: `@inproceedings{crankshaw2017clipper, title={Clipper: A Low-Latency Online Prediction Serving System}, author={Crankshaw, Daniel and Wang, Xin and Zhou, Giulio and Franklin, Michael J. and Gonzalez, Joseph E. and Stoica, Ion}, booktitle={NSDI}, pages={613--627}, year={2017}}`

---

## PART C. Journal metrics

Access: SCImago (scimagojr.com) returned 403 for all five titles. ScienceDirect guide-for-authors pages returned 403. Springer (link.springer.com/journal/10586) redirected to a login page. Wiley (onlinelibrary) returned 403. Scopus redirected to an Elsevier login. The Clarivate JCR page loaded with no data. ACM DL returned 403. Resurchify pages returned 403. The Elsevier shop pages were readable for JSA, JSS and FGCS and gave impact factors without a year. Everything below is therefore from secondary aggregators or Elsevier shop pages, and none of it is a SJR quartile by subject category.

| Journal (publisher) | Impact factor (source, year) | SJR 2024 (source) | Quartile (source) | Other |
|---|---|---|---|---|
| Journal of Systems Architecture (Elsevier, ISSN 1383-7621) | 5.3, 5-year 4.5 (Elsevier shop page, year not stated); 5.210 (SciJournal, says JCR 2024); 4.1 (another aggregator) | 1.220 (one aggregator); 2025 value 1.068 | Conflicting: Q1 Software (one aggregator) vs Q2 (SJR claim, other aggregator). Not confirmed. | CiteScore 7.2 / 8.7 / 10.5 from three aggregators, years unclear. APC and length not found. |
| Journal of Systems and Software (Elsevier, ISSN 0164-1212) | 3.8, 5-year 4.3 (Elsevier shop page, year not stated); 4.1 (BioxBio, S-Logix, 2024); 6.090 (SciJournal, flagged unreliable) | not retrieved | Q1 (Journal Metrics, researcher.life); Q2 (S-Logix). Not confirmed. | APC and length not found. |
| Future Generation Computer Systems (Elsevier, ISSN 0167-739X) | 5.9, 5-year 5.7 (Elsevier shop page, year not stated); 6.1 (Spanish university listing, cites JCR 2024); 9.190 (SciJournal); 8.95 (Resurchify, Scopus-based) | 1.551 (two aggregators) | Q1 (SJR, two aggregators). Not confirmed. | Open access: hybrid per one source, OA per Wikipedia. APC in USD not found. |
| Software: Practice and Experience (Wiley, ISSN from memory, UNVERIFIED) | 3.830 (one tracker, 2024; 4.130 for 2025); 2.7 (another); 3.5 (a third). Wiley page not reached. | not retrieved | Q1 (subfield, Journal Metrics); Q2 (SJR claim from one site). Not confirmed. | APC and length not found. Note: the earlier Wiley link I used (10970266) is the wrong ID; the eISSN check was not completed. |
| Cluster Computing (Springer, ISSN from memory, UNVERIFIED) | 4.1 (Journal Metrics, S-Logix, 2024); 7.530 (SciJournal, source unclear); Springer page 4.4 (2022) | 1.04 (Resurchify, S-Logix) | Q1 in Computer Science Information Systems and Theory and Methods (Journal Metrics). Not confirmed. | Hybrid OA under CC BY (MPG record). Springer submission guidelines not reached. |

Guide for Authors (length, formatting, template) and APC were not retrieved for any of the five. Elsevier shop pages gave APC fields without an amount. The only Journal of Systems Architecture author-pack copy found is dated 2018 and gave no word limit or APC.

Bottom line: impact factors for the same journal differ by up to about 2x across sites, the year is missing on the Elsevier pages, and SJR quartiles per subject category are not confirmed for any journal. Before this goes into a paper, check JCR (Web of Science) and SCImago directly, and read each journal's Guide for Authors on the publisher site.
