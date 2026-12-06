# Target journal survey: systems, edge/CPU inference, scheduling

Compiled 2026-12-07 from web search. Publisher sites (ScienceDirect, Wiley, Springer), SCImago (scimagojr.com) and Clarivate pages returned HTTP 403 or redirect loops to WebFetch, so **no figure below was read from a primary source**. Values come from third-party aggregators (SciJournal, Bioxbio, Resurchify, researcher.life, Journal Metrics, LetPub, a university research-information page) and secondary pages (Wikipedia). Aggregators disagree with each other on several figures. Everything not confirmed by a primary source is marked UNVERIFIED. Before submitting, check each value on scimagojr.com, JCR (Web of Science), and Scopus Sources.

Year convention: "(2025)" means the year the source attributes to the figure, not the year it was retrieved.

---

## 1. Journal of Systems Architecture (JSA)

- **Publisher:** Elsevier (ISSN 1383-7621 per the ScienceDirect URL pattern; UNVERIFIED).
- **SJR quartile and category:** Conflicting. Resurchify lists SJR 1.22 (2024-2025) with Q1 in Hardware and Architecture and Q1 in Software. Journal Metrics (OpenAlex-based, not SJR) lists Q1. researcher.life lists Q2 in Software. Treat best quartile as Q1 for Hardware and Architecture (year: 2024-2025, aggregator-reported); UNVERIFIED against SCImago.
- **SJR score:** 1.068 for 2025, 1.220 for 2024 (SciJournal). UNVERIFIED.
- **Impact factor:** 6.220 (2025), 5.210 (2024) per SciJournal; 5.3 (2025, labelled 2026 update) per Bioxbio; 4.7 per Exaly (year not stated). Values conflict; UNVERIFIED against JCR.
- **CiteScore:** UNVERIFIED (not retrieved).
- **Indexing:** Scopus and SCIE/JCR are implied by the aggregators; UNVERIFIED against the publisher page.
- **Scope statement:** UNVERIFIED (ScienceDirect page not accessible). Working summary from general knowledge, to be checked: architecture of computer-based systems, including embedded, real-time, and cyber-physical systems, with hardware/software co-design and system-level optimization.
- **Article length / format:** UNVERIFIED (guide for authors not accessible).
- **Open access / APC:** Hybrid Elsevier model (UNVERIFIED). APC amount: UNVERIFIED.
- **Call for papers page exists:** https://www.sciencedirect.com/journal/journal-of-systems-architecture/about/call-for-papers (listed in search results; not read).

**Comparable recent papers (from search snippets; not opened):**

| Year | Title | Notes | URL |
|---|---|---|---|
| 2025 (vol. 167, Oct) | "Inference framework supporting parallel execution across heterogeneous accelerators" (Shin, Kim, Hong) | Parallel inference across NPUs/accelerators via LiteRT; accelerator-focused, not CPU-only | https://www.sciencedirect.com/science/article/abs/pii/S1383762125001808 |
| 2025 (DOI 10.1016/j.sysarc.2025.103597) | "Adaptive scheduling of online inference pipelines at the edge: A post-hoc request-oriented approach" (PRAS) | Request-adaptive scheduling for DNN inference pipeline serving at the edge; closest scheduling match | https://www.sciencedirect.com/science/article/abs/pii/S1383762125002693 |
| 2024 | "A high-performance dataflow-centric optimization framework for deep learning inference on the edge" (Xenos; with d-Xenos distributed extension) | Dataflow optimization for edge inference, multi-device speedup reported | https://www.sciencedirect.com/science/article/abs/pii/S1383762124001176 |

---

## 2. Journal of Systems and Software (JSS)

- **Publisher:** Elsevier (ISSN 0164-1212; per Wikipedia).
- **SJR quartile and category:** Q1 in Software Engineering and in Theory and Methods, JCR 2024 (aggregator-reported; UNVERIFIED against SCImago/JCR). SCImago category page was reachable in search but did not show the JSS row.
- **SJR score:** 0.975 (2024, university listing); 0.950 (2025, aggregator). UNVERIFIED.
- **CiteScore:** 9.4 (2024, university listing); 10.1 and 8.9 reported by other aggregators, years not stated. UNVERIFIED.
- **Impact factor:** Not confirmed for a recent year. Wikipedia infobox gives 2.829 (2020) and body cites 3.514 (2021 JCR). Both are outdated. Current JCR IF: UNVERIFIED.
- **Indexing:** Scopus, MIAR, JSTOR, NLM, W&L, CODEN (per Wikipedia). Web of Science SCIE/JCR: implied by the JCR category quartile above; UNVERIFIED.
- **Scope statement (from Wikipedia, secondary):** Research papers, state-of-the-art surveys, and practical experience reports on software engineering, programming methodology, and hardware/software systems. Topics include real-time, distributed, and concurrent systems, software metrics, reliability models, performance, and management.
- **Article length / format:** UNVERIFIED (ScienceDirect guide not accessible).
- **Open access / APC:** Hybrid Elsevier model (UNVERIFIED). APC amount: UNVERIFIED.

**Comparable recent papers (from search snippets; not opened):**

| Year | Title | Notes | URL |
|---|---|---|---|
| 2025 (vol. 230, Dec) | "Insights into resource utilization of code small language models serving with runtime engines and execution providers" | Serving configurations and resource use; relevant to CPU execution providers, but about energy/runtime rather than request scheduling | https://www.sciencedirect.com/science/article/pii/S0164121225002432 |

No JSS paper on ML inference scheduling or edge/CPU inference was found in 2023-2026 search results. The search surfaced JSS issue pages (vols. 219, 221, 224, 230) but not their article lists. This is a gap to check manually on ScienceDirect.

---

## 3. Software: Practice and Experience (SPE)

- **Publisher:** Wiley (ISSN 0038-0644; UNVERIFIED).
- **SJR quartile and category:** Q2 per most aggregators (SJR, year not stated; UNVERIFIED). Journal Metrics lists Q1, but it uses OpenAlex data and its own score, not SJR. Web of Science quartile Q2 in Software Engineering per LetPub (year not stated; UNVERIFIED).
- **SJR score:** 0.816 (2023). UNVERIFIED.
- **Impact factor:** 3.807 (2023 JCR), 4.190 (2022) from a single aggregator page. UNVERIFIED against JCR. Newer year not found.
- **CiteScore:** 4.8 per most aggregators (year not stated). LetPub shows 8.4 (crowdsourced). UNVERIFIED.
- **Indexing:** Scopus and SCIE implied by JCR/Scopus metrics; UNVERIFIED against the Wiley page.
- **Scope statement:** UNVERIFIED (Wiley page returned 404 or was blocked). Working summary, to be checked: software engineering practice with an emphasis on experience reports, tools, and systems software.
- **Article length / format:** UNVERIFIED.
- **Open access / APC:** Wiley hybrid model (UNVERIFIED). APC amount: UNVERIFIED.

**Comparable recent papers:**

| Year | Title | Notes | URL |
|---|---|---|---|
| 2025 (vol. 55, issue 3) | "On Optimizing Resources for Real-Time End-to-End Machine Learning in Heterogeneous Edges" (Nguyen) | CPU and GPU provisioning for ML inference microservices on edge; compares with Kubernetes default scheduler (late-response rate 2.42% vs 9.72%, per search snippet) | https://onlinelibrary.wiley.com/doi/10.1002/spe.3383 |
| 2024 (vol. 54, issue 7) | "Container-based data-intensive application scheduling in hybrid cloud-edge collaborative environment" (Tang) | Container scheduling for ML preprocessing, training, and inference across cloud-edge; testbed with Raspberry Pis and PCs | https://onlinelibrary.wiley.com/doi/abs/10.1002/spe.3195 |
| 2026 | "LLM4ETS: Self-Evolving Algorithm Design for Edge Task Scheduling via Large Language Models" (Zhao) | Edge task scheduling; outside the 2023-2025 window, listed for completeness | https://onlinelibrary.wiley.com/doi/10.1002/spe.70110 |

---

## 4. Future Generation Computer Systems (FGCS)

- **Publisher:** Elsevier (ISSN 0167-739X; UNVERIFIED).
- **SJR quartile and category:** Q1 in Software (per aggregator; year not stated; UNVERIFIED against SCImago).
- **SJR score:** 1.484 (2025, SciJournal). UNVERIFIED.
- **CiteScore:** 18.7 (year not stated; two aggregators). UNVERIFIED.
- **Impact factor:** 8.220 (2025), 9.190 (2024), per SciJournal. Wikipedia cites 7.187 (2019 JCR). Other aggregator gives a band of 5 to 10. UNVERIFIED against JCR.
- **Indexing:** Scopus and SCIE are expected; UNVERIFIED.
- **Scope statement:** UNVERIFIED (ScienceDirect page not accessible). Working summary, to be checked: computing systems for scientific and large-scale applications, including cloud, edge, and distributed/parallel systems, with emphasis on new paradigms and infrastructure.
- **Article length / format:** UNVERIFIED.
- **Open access / APC:** Hybrid Elsevier model, with some open-access articles (e.g., article 108030 is listed as open access in search results). APC amount: UNVERIFIED.

**Comparable recent papers (from search snippets; not opened):**

| Year | Title | Notes | URL |
|---|---|---|---|
| 2025 (vol. 162, Jan) | "DIDS: A distributed inference framework with dynamic scheduling capability" | Distributed DNN inference across edge devices with runtime "Dynamic Push" scheduler | https://www.sciencedirect.com/science/article/abs/pii/S0167739X2400400X |
| 2025 (vol. 173, Dec) | "Adaptive heuristics for scheduling DNN inferencing on edge and cloud for personalized UAV fleets" | Edge-vs-cloud scheduling of DNN inference under latency and cost trade-offs | https://www.sciencedirect.com/science/article/abs/pii/S0167739X25001694 |
| 2025 (year UNVERIFIED; article 108030) | "A task offloading and batch scheduling framework for Edge-assisted inference" (Spatharakis et al.) | Batch scheduling of offloaded inference tasks on edge GPUs; open access per search snippet | https://www.sciencedirect.com/science/article/pii/S0167739X25003255 |

Also surfaced, not verified as FGCS: "Optimizing CPU-GPU resource scheduling with deep reinforcement learning" (https://www.sciencedirect.com/science/article/abs/pii/S0167739X25003607). Journal shown as FGCS by URL pattern only; year UNVERIFIED.

---

## 5. Cluster Computing (Springer)

- **Publisher:** Springer Science+Business Media (ISSN 1386-7857, per Wikipedia). Established 1998.
- **SJR quartile and category:** Conflicting. Journal Metrics says JCR Q1. researcher.life says SJR Q3. LetPub lists Computer Science quartiles of Q2 and Q1 in two categories, dates not clear. No primary SCImago value was retrieved. UNVERIFIED.
- **SJR score:** 1.014 (2025) and 1.069 (2023, university listing). UNVERIFIED.
- **Impact factor:** 5.5 (2026 release, based on 2025 citation data, Journal Metrics); 7.680 (2025) and 7.530 (2024) per SciJournal; 4.4 (2022) per Springer page (via search summary); 1.809 (2020) per Wikipedia. The values conflict widely. UNVERIFIED against JCR.
- **CiteScore:** 9.7 (2023, university listing); 8.7 (LetPub, year not stated); 4.7 (researcher.life, probably outdated). UNVERIFIED.
- **Indexing:** Scopus and SCIE per Springer's own listing, implied by the JCR figures above; UNVERIFIED against the Springer page.
- **Scope statement (from Wikipedia, secondary):** Peer-reviewed journal covering parallel processing, distributed computing systems, and computer communication networks.
- **Article length / format:** UNVERIFIED.
- **Open access / APC:** Springer hybrid model (UNVERIFIED). APC amount: UNVERIFIED.

**Comparable recent papers:**

| Year | Title | Notes | URL |
|---|---|---|---|
| 2025 (DOI 10.1007/s10586-025-05386-x; year inferred from DOI) | "Adaptive partitioning of DNNs for resource-efficient inference on edge clusters" (Nazir, Lone, Najar) | DNN partitioning for edge cluster inference; reports ~40% lower communication overhead (search snippet) | https://link.springer.com/article/10.1007/s10586-025-05386-x |

Other edge-inference scheduling papers surfaced by search (HERA, Jellyfish, multi-exit DNN scheduling) were **not** confirmed as Cluster Computing papers. The DOI prefix of HERA (s00607) points to *Computing*, and s11227 to *The Journal of Supercomputing*, and s11241 to *Real-Time Systems*. Those were not included in the table.

---

## Summary of gaps

1. No primary-source (SCImago, JCR, publisher) metric was retrieved for any of the five journals. Every figure above is UNVERIFIED.
2. The aggregators disagree on SJR quartile for JSA (Q1 vs Q2), SPE (Q2 vs Q1 in Journal Metrics), and Cluster Computing (Q1 vs Q3).
3. No JSS 2023-2026 paper on ML inference or edge/CPU inference was found. Manual ScienceDirect search needed.
4. Scope statements, article lengths, and APCs for JSA, JSS, SPE, FGCS, and Cluster Computing could not be retrieved. Check each journal's Guide for Authors.
5. Recommended check before submission: scimagojr.com journal pages (with the year noted), JCR (Web of Science) for the latest IF, and the publisher "Aims and Scope" and "Guide for Authors" pages.
