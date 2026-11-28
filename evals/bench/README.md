# Behavioral benchmark

Each task under `tasks/` has a small repository (`repo/`) with a written spec and a few
visible tests, plus hidden tests (`hidden/`) that check every requirement in the spec.
An arm implements the spec without seeing the hidden tests; the hidden tests grade it.

```sh
evals/bench/run_arm.sh build ledger   # /veriloop:build with the worker model
evals/bench/run_arm.sh solo ledger    # the session model alone, no skills
```

Results land in `$TMPDIR/veriloop-bench/` (`*.hidden.txt` for the score,
`*.claude.json` for cost and turns). These runs make real model calls.

Results on 2026-11-28 with 0.19.0 (all scored 49/49 hidden tests):

| Arm | Time | Cost |
|---|---|---|
| 0.19.0 `/veriloop:work` loop | ~19 min | $6.80 |
| subagent + one review | ~7 min | $2.62 |
| solo | ~2 min | $0.73 |
| 1.0.0 `/veriloop:build` (worker = sonnet) | ~7.5 min | $1.71 |

The 1.0.0 build run split its cost about evenly between the session model (Opus) and
the worker (Sonnet), and left every acceptance test file unchanged.
