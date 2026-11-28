---
name: build
description: >
  Implement a confirmed Veriloop spec until its acceptance tests pass, with a cheaper
  worker model writing the code and the session model checking the result. Use when the
  user asks to implement, build, or carry out a confirmed spec: "구현해줘", "명세대로
  만들어줘", "build this spec". Requires a confirmed `IA.md` with acceptance tests; routes
  to the spec skill when there is none.
---

# Build

The confirmed spec and its acceptance tests are the contract. The worker writes code
until the tests pass; this session checks the result with commands, not by rereading the
worker's reasoning, and keeps its own context for decisions.

## 0. Setup

- If `.veriloop.json` is missing at the repository root, run the `init` skill first.
- Find the confirmed `IA.md` (from the user's words or the most recent one for this
  work). If there is none, or it has no acceptance tests, run the `spec` skill and come
  back after the user confirms.
- Note the acceptance test files listed in 수용 기준 and run them once: new-behavior
  tests should fail. If one cannot run, fix the environment or go back to the spec.

## 1. Delegate the implementation

Start one subagent on the `worker` model. Brief it with:

- the path of `IA.md` and the acceptance test files;
- the 범위 section: what may and may not change;
- the repository's house rules (`AGENTS.md`, `CLAUDE.md`, linters) and its test command;
- the rule that the acceptance tests are fixed: it may add tests, but must not edit,
  skip, weaken, or delete the listed ones;
- what to send back: changed files, the test command and its result, and anything that
  blocked it, in plain text.

For large work, split by independent parts of 범위 and give each part its own worker.
Run parts in parallel only when they touch different files.

## 2. Check the result yourself

Do not trust the worker's report; check:

1. Run the acceptance tests and the repository's existing test suite.
2. `git diff --stat` and `git diff -- <acceptance test files>`: the listed tests must be
   unchanged, and every changed file must be inside 범위.
3. If the repository has a linter, formatter, or type checker that CI runs, run it.

## 3. Fix failures

If a check fails, send the worker only the failing output (trimmed to what matters) and
the rule it broke, and repeat step 2. If two rounds in a row end with the same failure,
stop delegating: fix it yourself when the cause is clear, otherwise ask the user. If
passing a test seems to require changing the test or the spec, stop and ask the user;
that is a spec change and goes through the `spec` skill.

## 4. Review when the risk grade says so

Run one review when 위험 등급 is `높음`, when the user asked for `--review`, or when the
change grew beyond what the spec described. Skip it otherwise, and when the user said
`--no-review`.

Start one subagent on the `reviewer` model and have it follow the `review` skill
against `IA.md` and the current diff. Send each `Failed` finding to the worker with its
evidence, then rerun step 2 and confirm yourself that each one is resolved. Do not
review again. Report `Warning` findings to the user without acting on them.

## 5. Report

Report in Korean:

- what changed, by file;
- every `AC-<n>` with Pass, Fail, or Deferred (수동 / 배포 후);
- the existing test suite result;
- the review result, or why there was none;
- anything not done or not verified.

Do not commit, push, or open a PR unless the user asks.
