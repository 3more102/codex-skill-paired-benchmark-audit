---
name: paired-benchmark-audit
description: Audit a local baseline-versus-candidate performance benchmark with paired timings, correctness checks, declared trial count, balanced execution order, practical speedup threshold and exact sign test. Use for ordinary software optimization or timing-regression evidence, not hardware certification or data collection from external systems.
---

# Paired benchmark audit

Use this workflow when the performance claim depends on reproducible paired software measurements rather than a single fast run.

1. Define the workload, units, timing boundary, correctness oracle, minimum useful speedup and significance level before measurement. Declare the number of pairs (at least six); do not stop once significance is obtained or exclude slower results afterward. Keep inputs, build flags, resource limits, host, warm-up and measurement method the same between variants. Record workload/seed, source revision, tool versions and commands. Avoid benchmarking both versions at once if they share resources. Use independent pairs and randomize or prebalance baseline-first and candidate-first order.
2. Run the actual workload, checking correctness on every run (same outputs or declared numerical tolerance, not just exit status). Keep attempts and failures, including timeouts with elapsed time, in the log. Use the same timing unit for all rows and both variants. If a timing or result is unavailable, mark the study incomplete, not a passing subset.
3. Save complete CSV in actual paired execution order with exact header:
   `pair,order,baseline_ms,candidate_ms,baseline_check,candidate_check`.
   Pair IDs are consecutive 1..N, order AB means baseline first, BA candidate first, check fields are PASS or FAIL. Times are positive finite milliseconds. Counts of AB/BA must differ by at most one and both must appear.
4. Run the bundled read-only checker:
   `python path/to/paired-benchmark-audit/scripts/audit.py timings.csv --declared-pairs 12 --minimum-speedup 1.10 --alpha 0.05`.
   Use thresholds declared before measurement. Speedup is baseline time divided by candidate time (>1 favors candidate). The practical threshold applies to the median of paired ratios overall and separately within both order groups. It also uses an exact upper-tail binomial sign test on the number of pairs strictly exceeding the threshold, with ties conservatively counted as non-wins: p = sum[C(N,k)/2^N] for k from wins through N. This tests whether the probability of exceeding the practical threshold is greater than one half under independent matched trials; it does not require normal timings.
5. A PASS means supplied complete evidence meets every declared test. A FAIL may mean a correctness failure, insufficient statistical evidence, or inadequate median speedup. INVALID means malformed, incomplete or unbalanced input. Do not interpret FAIL as proof that candidate performance is worse, or balanced order as proof of independence. Do not present timing statistics if any correctness check failed. Expose every pair, ties, both order-group medians, exact sign-test result and practical threshold. Preserve raw timing records.
6. Report actual measured results only. If the data are synthetic or supplied rather than independently measured, say so. Do not claim support for a particular hardware accelerator, deployment, or real-world performance from this auditor. It does not generate timing samples, alter source files, reach outside the workspace, or publish any results.

If the user needs an actual benchmark, first run the project's native benchmark and correctness entrypoint. Evidence from the included synthetic fixtures tests only the auditor.
