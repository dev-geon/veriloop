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
- Read the `worker` and `reviewer` roles from `.veriloop.json`. A role is a model name,
  or an object with `model` and an optional `effort`. Start a role's subagent on its
  model and, when it has an effort, at that effort; with none, set no effort. If the
  host cannot set an effort for a subagent, tell the user and continue on the model
  alone.
- Find the confirmed `IA.md` (from the user's words or the most recent one for this
  work). If there is none, or it has no acceptance tests, run the `spec` skill and come
  back after the user confirms.
- Note the acceptance test files listed in 수용 기준 and run them once: new-behavior
  tests should fail. If one cannot run, fix the environment or go back to the spec.

## 1. Delegate the implementation

Start one subagent on the `worker` model and effort. Brief it with:

- the path of `IA.md` and the acceptance test files;
- the 범위 section: what may and may not change;
- the repository's house rules (`AGENTS.md`, `CLAUDE.md`, linters) and its test command;
- the rule that the acceptance tests are fixed: it must not edit, skip, weaken, or
  delete the listed test files, and tests it adds go in new files;
- the rule that descriptions stay true: where the change makes a comment, a doc
  comment, or a document listed in 범위 say something the code no longer does, it
  corrects that in the same change. It never edits `IA.md`; a spec statement that turns
  out wrong is reported back;
- what to send back: changed files, the test command and its result, and anything that
  blocked it, in plain text.

For large work, split by independent parts of 범위 and give each part its own worker.
Run parts in parallel only when they touch different files.

## 2. Check the result yourself

Do not trust the worker's report; check:

1. Run the acceptance tests and the repository's existing test suite.
2. `python3 ../../scripts/check.py guard <path of IA.md>` (the script path is relative
   to this skill's directory; use `python` where `python3` is not installed): the listed
   test files must be unchanged since the spec was committed. If the spec was never
   committed, the guard cannot compare; read `git diff -- <acceptance test files>`
   yourself and say in `BUILD.md` that the tests were not protected by a commit.
   Then `git diff --stat`: every changed file must be inside 범위.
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

Start one subagent on the `reviewer` model and effort and have it follow the `review`
skill against `IA.md` and the current diff; it writes `REVIEW.md` next to `IA.md`. Tell
it the model and effort it runs on, so its report can name them. Send each `Failed`
finding to the worker with its evidence, then rerun step 2 and confirm yourself that
each one is resolved, and record that in `REVIEW.md` under `### 반영 결과` as the `review`
skill defines it: the line `**미해결 Failed**: <n>`, then one table row per finding. Do
not review again. Report `Warning` findings to the user without acting on them; when the
user decides one, update its row. Whatever changes after the review beyond fixing its
findings — a spec revision, new behavior, a scope change — goes on that section's
`**리뷰 뒤에 바뀐 것**` line, because no review covers it.

## 5. Write BUILD.md

Write `BUILD.md` next to `IA.md`, in Korean, from what you checked yourself rather than
from the worker's claims. Overwrite it when the build runs again for the same spec.

```
# 구현: <작업 제목>

## 요약          ← what was built, in one paragraph
## 변경 파일     ← each changed file and what changed in it
## 구현 방식     ← how it works; choices the spec left open and what was chosen
## 테스트 케이스 ← acceptance tests by AC-<n>; tests the worker added, and what each covers
## 검증 결과     ← every AC-<n> with Pass / Fail / Deferred(수동·배포 후), the existing suite,
                   lint or type checks, and confirmation the acceptance tests were unchanged
## 리뷰          ← the review verdict and how each Failed finding was resolved, or why
                   there was no review (risk grade)
## 남은 일       ← anything not done or not verified
```

## 6. Report

Tell the user in Korean where `BUILD.md` (and `REVIEW.md`, if a review ran) is, every
`AC-<n>` result, and anything not done or not verified.

Do not commit, push, or open a PR unless the user asks.
