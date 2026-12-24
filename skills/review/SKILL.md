---
name: review
description: >
  Review a concrete code change before it lands — a diff, uncommitted work, a branch, or
  a PR, written by a person or an agent — across five lenses: consistency, performance
  and cost, security, spec fidelity, and compatibility. Use on review, check, verify,
  final pass, 검토, 리뷰, 확인, or 훑어보기 requests, and from the build skill for
  high-risk changes. Also applies the findings when the user asks ("리뷰 지적사항
  반영해줘"). Not for reviewing documents or designs.
---

# Review

Tests already check the behavior the spec states. A review earns its cost only on what
tests cannot see: code that drifts from how this repository works, work that costs more
than it should, security holes, changes the spec never asked for, and consumers the
tests never reach. Report only what you verified against the code.

## 0. Setup

- If `.veriloop.json` is missing at the repository root, run the `init` skill first.
- Find the spec: a confirmed `IA.md`, a ticket, or a design doc the user names. If there
  is none, ask the user for the intent in a sentence or two, or offer the `spec` skill.
  Without any statement of intent, skip the spec fidelity lens and say so.
- If this session wrote the change, run the review in a fresh subagent on the `reviewer`
  role instead of here, so the reviewer judges the code rather than its author's plan.
  The role in `.veriloop.json` is a model name, or an object with `model` and an
  optional `effort`: start the subagent on that model and, when the role has an effort,
  at that effort; with none, set no effort. If the host cannot set an effort for a
  subagent, tell the user and continue on the model alone.

## 1. Scope

Identify exactly what changed (`git diff`, the branch against its base, or the PR) and
read every changed file in full, not just the hunks. Read the house rules (`AGENTS.md`,
`CLAUDE.md`, linters) and a few sibling files of the changed code to learn how this
repository is written.

## 2. Five lenses

Work through each lens. For each one, either record findings or one line saying what you
checked and why it is clean.

1. **Consistency** — Does the change follow this repository's existing patterns: naming,
   layering, error handling, dependency wiring, test style, file placement? Is it
   readable to the next person, without needless abstraction, dead options, or
   speculative generality? Name the sibling file or rule it departs from.
   See `references/conventions.md` (and `references/csharp-conventions.md` for C#).
2. **Performance and cost** — Does it do more work than needed: I/O or queries in a loop,
   unbounded reads, missing pagination, repeated computation, quadratic scans? Does it
   add metered calls (cloud database units, paid APIs, log ingestion) that grow with
   data or traffic? See `references/performance.md` and `references/cost.md`.
3. **Security** — Untrusted input reaching queries, shells, paths, or templates; missing
   authorization checks; secrets in code, logs, or errors; data deleted, lost, or left
   half-written on failure.
4. **Spec fidelity** — Files changed outside the spec's scope; acceptance tests edited,
   skipped, or weakened; behavior added that the spec did not ask for; code that passes
   the tests by special-casing their inputs instead of implementing the rule. Code that
   provably violates a statement in the spec is `Failed` even when no acceptance test
   covers that statement.
5. **Compatibility** — Callers, serialized fields, stored documents, public APIs,
   configuration, and message formats that the change affects but the tests do not
   reach. Show the consumer that breaks. See `references/compatibility.md`.

## 3. Verify each finding

Before reporting a finding, trace it: the caller that breaks, the loop and query that
cost too much, the input that reaches the sink, the sibling file the code contradicts.
Run cheap relevant tests when that settles a question. Mark each finding `Confirmed`
(traced) or `Needs verification` (plausible, not fully traced). Drop what you cannot
support. Three verified findings beat ten guesses.

## 4. Report

Write in Korean; keep the verdict and severity words, code, and paths as they are.

```
## 리뷰: <변경 요약>

**판정**: Pass | Pass with warnings | Fail

- 대상: <리뷰한 커밋 범위, 브랜치, 또는 커밋 전 작업 트리>
- 리뷰어: <모델>, 추론 수준 <수준 또는 "지정 없음">

<무엇을 바꿨고 전체적으로 어떤지 한 문단>

### 지적사항

#### [Failed] <제목>
<파일>:<줄> — 근거, 왜 문제인지, 고치는 방향 (Confirmed / Needs verification)

#### [Warning] <제목>
...

### 통과한 관점
<관점마다 한 줄: 무엇을 확인했고 왜 문제가 없는지>

### 확인하지 못한 것
<돌리지 않은 테스트·빌드, 보지 못한 데이터·환경, 끝까지 추적하지 못한 경로. 없으면 "없음">
```

`리뷰어` names the model and effort that ran the review. A subagent takes them from its
brief; write only what you know. `### 확인하지 못한 것` is the boundary of the review: a
lens listed as clean was checked only up to what this section names, so put every limit
here rather than in the summary paragraph.

Save the report as `REVIEW.md` next to the spec's `IA.md`, overwriting it on a re-review
of the same work. Without an `IA.md`, save it where the repository keeps documents, in a
directory named for the change, and tell the user the path. Also give the verdict and
the findings in the conversation.

- `Failed`: must not land as is — broken behavior, data loss or corruption, a security
  hole, cost that grows without bound, a broken consumer, a weakened acceptance test.
- `Warning`: worth fixing, but a person may accept it.
- Any `Failed` → `Fail`; only warnings → `Pass with warnings`; nothing → `Pass`.

## 5. Applying findings

Only when the user (or the build skill) asks: fix every `Failed` finding, and a
`Warning` only when it is safe and in scope or the user asks. Make the smallest coherent
fix, rerun the relevant tests, and confirm the finding's evidence is gone. Never edit
acceptance tests to make a finding disappear.

Add a `### 반영 결과` section to `REVIEW.md`:

```
### 반영 결과

**미해결 Failed**: <n>

| 지적 | 처리 | 확인 |
|---|---|---|
| [Failed] <제목> | 고침 — <무엇을 바꿨는지> | <고치기 전 실패하고 고친 뒤 통과한 테스트, 또는 실행한 명령> |
| [Warning] <제목> | 그대로 둠 — <이유와 누가 정했는지> | — |

**리뷰 뒤에 바뀐 것**: <지적 반영 밖에서 바뀐 것: 명세 개정, 새 동작, 범위 변경. 없으면 "없음">
```

Its first line is `**미해결 Failed**: <n>`, the number of `Failed` findings still
unresolved, written exactly so because CI reads it. The table has one row per finding,
`Failed` and `Warning` alike: 처리 is `고침` or `그대로 둠` with what was done or why, and
a `Warning` nobody has decided yet is `보고함`. The review ran once, so nothing changed
after it was reviewed; `**리뷰 뒤에 바뀐 것**` tells the reader what changed beyond fixing
the findings.
