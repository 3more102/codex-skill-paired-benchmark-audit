# Paired performance benchmark audit — Codex skill

Review predeclared paired software timing data without selecting fastest runs. The checker enforces complete paired evidence, correctness results, balanced execution order, practical median speedup and an exact conditional sign test. Standard library only, no network or runtime runner.

## Installation

Clone this repo or copy the `.agents/skills/paired-benchmark-audit/` directory to an existing project's `.agents/skills/`. Open the project in a new Codex session and invoke it with:

> $paired-benchmark-audit Audit my existing paired baseline/candidate performance measurements. Use the predeclared trial count, correctness criterion and useful speedup threshold. Preserve every result.

See [official Codex skill documentation and evaluation](https://developers.openai.com/blog/eval-skills).

## Reproduce

Python 3.10+:

```sh
python .agents/skills/paired-benchmark-audit/scripts/audit.py examples/paired_positive.csv --declared-pairs 12 --minimum-speedup 1.1 --alpha 0.05
python -m unittest discover -s tests -v
```

The synthetic positive example has 12 pairs, six of each execution order, speedup 1.25 in every pair, strict wins 12/12 at declared 1.10, sign-test p=1/4096. The separate regression example has one extreme favorable outlier and 11 unfavorable timings and must fail. The tests also independently enumerate sign outcomes for a second small positive study.

## Design

Exact header: `pair,order,baseline_ms,candidate_ms,baseline_check,candidate_check`. Positive finite decimal times in milliseconds. Pair IDs start at 1, consecutive; AB means baseline first and BA candidate first; counts differ by at most one. Both checks must be PASS or FAIL. Pair count, speedup (>1) and alpha (>0, <0.5) are mandatory; count 6–1000. Numeric inputs up to 50 significant digits and exponent magnitude 1000.

All decisions use exact rational arithmetic; display strings round to 16 significant digits. Speedup = baseline/candidate. The median of the paired ratios overall and both order medians must meet or exceed minimum speedup. The exact one-sided binomial sign test uses strict wins over the practical threshold and counts ties as non-wins; p≤alpha required. Independence of pairs, appropriate experimental controls, predeclared sample size/threshold, and meaningful correctness oracle must be verified separately. No timing statistics are reported if any run failed its correctness check. No automatic exclusion or cherry-picking.

Exit 0 PASS; exit 1 FAIL (any criterion or correctness gate failed, not necessarily a proven regression); exit 2 INVALID (malformed/incomplete/unbalanced evidence or invalid criteria). This tests supplied data, not actual machine performance; sample data are synthetic. The program never changes the input CSV or publishes anything. No Codex model invocation claimed.
