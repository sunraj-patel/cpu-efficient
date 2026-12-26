# E8 protocol (written 2026-12-24, before any E7 or E8 result)

External-validity check, not a new hypothesis test for the method.
- Arrivals: Azure LLM inference trace 2023 (conversation), timestamps only; 10 consecutive-request windows
  (overlapping) compressed to 12 s. Models, sizes, deadlines and payloads remain synthetic.
- Loads 400, 700, 1000 req/s times the node rate scale; deadline floors 8 and 32 ms; 10 repetitions.
- Policies: edf_predexp, sjf_predexp, slo, fixed6, fixed8, sync, and stock Ray Serve 2.61.0 with
  max_queued_requests 4, 8, 16 (best of the three reported per cell, which favours Ray).
- Ray Serve has no per-request deadline and was not tuned beyond the queue bound, disabled access
  logging and its throughput-optimised mode. CPU pinning is the same (CPUs 0-5, two replicas).
- Metrics and tests as in E7. All cells are reported.
