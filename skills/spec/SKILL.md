---
name: spec
description: >
  Write and confirm the specification for one concrete piece of upcoming work, together
  with the acceptance tests that hold any implementation to it. Use before implementing
  a feature, fix, or refactor: "write a spec", "spec this first", "명세 작성해줘",
  "명세부터 만들자", "이 작업 명세로 정리해줘". The build and review skills route here
  when no confirmed spec exists. Not for project-wide documentation or for reviewing an
  existing spec.
---

# Spec

Models now implement well when they know exactly what to build. Almost every failure
left is a decision nobody made or an edge case nobody wrote down. This skill closes
both before any code is written: it asks the user every decision that is theirs, and it
turns the agreed behavior into tests that fail today and must pass when the work is
done. The confirmed spec and its tests are the contract the build skill works to.

## 0. Setup

If `.veriloop.json` is missing at the repository root, run the `init` skill first, then
continue here.

## 1. Read the code

Read before interpreting the goal. Existing code shows what is true now and how this
repository does things; it does not decide what the work should do.

- House rules: `AGENTS.md`, `CLAUDE.md`, `CONTRIBUTING.md`, linter and formatter configs.
- Conventions: siblings of the code the goal touches — naming, layering, error
  handling, where and how tests are written.
- Test setup: the exact commands that run tests here, and what passes or fails today.
- Target code: the files the goal touches, their callers, and the stored or public
  contracts that must not break. Record what you rely on with `file:line`.

## 2. Close the decisions

List the load-bearing decisions the work has to answer: data shape and identity,
lifecycle and failure behavior, edge cases, interfaces and stored formats, and any
performance, cost, or permission bounds the work touches. Resolve each one by where the
answer lives:

- the code answers it → look it up, do not ask;
- the user's words already answer it → use them;
- only the user knows (domain, product, preference) or it is a technical choice they
  have not made → **ask**. Offer options with trade-offs and lead with your
  recommendation.

Never fill a load-bearing decision with a "reasonable default". Ask every question the
work needs; group them into rounds, and use several question calls if the host limits
how many fit in one.

## 3. Write IA.md

Save the spec as `IA.md` in a directory named for this work, where the repository keeps
documents (propose a path if there is no convention). Make sure git tracks that path.
Write it in Korean whatever language the conversation uses; keep code, identifiers,
paths, and commands as they are.

```
# <작업 제목>

## 목적         ← why this work exists, one paragraph
## 범위         ← in / out, explicitly; files or modules that may change
## 현재 동작    ← what the code does today, with file:line
## 목표 동작    ← what it must do when done
## 결정 사항    ← each decision from step 2 and who made it (user / code)
## 수용 기준    ← AC-<n>: one observable outcome each, with its test or command
## 위험 등급    ← 높음 / 보통 / 낮음, the grounds, and the one area where it fails worst
```

Write the committed statements to `references/requirement-quality.md`: permanent
`AC-<n>` identifiers, one outcome per criterion, no open thresholds ("빠르게",
"적절히"), no contradictions between sections. A criterion that only a human or a
deployed environment can check is marked `수동` or `배포 후` and does not block the build.

**Risk grade** decides now whether the build ends with a review, so nobody is asked
again later:

- `높음` — touches money, data deletion or loss, security or permissions, stored formats
  or migrations, concurrency, public APIs or callers the tests cannot reach, or metered
  external calls. The build ends with one review.
- `보통` — real behavior change, but the acceptance tests reach every consequence. No
  review unless asked.
- `낮음` — local, easy to revert, fully covered by tests. No review.

## 4. Write the acceptance tests

For every criterion that code can verify, write real test code in the place and style
this repository already uses, named so the `AC-<n>` it covers is visible. Turn each edge
case from step 2 into a test too.

- Test the outcome through the interface the spec names, not internals an
  implementation may choose differently.
- Make assertions exact enough that a plausible wrong implementation fails: the exact
  value, the exact error type, unchanged state after a failure, both sides of a boundary.
- Include tests for behavior that must not change.
- When correctness spans an input space too large to list (parsers, schedulers, money
  arithmetic), add a property-based or reference-comparison test.
- Use only fixtures, mocks, and local services the repository already supports. Never
  a real account, paid service, or shared data.

List the test files in 수용 기준 next to the criteria they cover. A criterion that cannot
be a test (a build, a lint, a local HTTP call) keeps its exact command.

## 5. Run them on today's code

Run every acceptance check once against the current code. A test for new behavior must
fail, and fail because the behavior is missing (an assertion or a missing symbol), not
because of a broken import, fixture, or environment. A failure from a test harness that
does not exist yet does not prove the check can run; when the real path depends on
something outside the code (a local service, a database, a CLI), confirm it is reachable
now. A new-behavior test that already
passes proves nothing; strengthen it. A test for preserved behavior must pass. Fix any
check that cannot run before going further.

## 6. Independent check

Ask one fresh subagent on the `reviewer` model from `.veriloop.json` to check the spec.
Give it `IA.md`, the acceptance tests, `references/requirement-quality.md`, and read
access to the code — not your reasoning. Ask it four things:

1. Is a load-bearing decision missing, or marked as the user's when the user never made it?
2. Does every required statement in 목표 동작 have an `AC-<n>` that checks it? Do sections
   contradict each other, or could two readers build different behavior?
3. Is any criterion or edge case untested, or any assertion weak enough that a wrong
   implementation passes?
4. Does the risk grade match what the change touches?

Bring each finding to the user as a question. Do not patch the spec silently.

## 7. Confirm

Show the user `IA.md`, the acceptance tests, their results on today's code, and the risk
grade, and ask them to correct and confirm. Only a confirmed spec counts; the tests and
the grade are part of it. Then state the path of `IA.md` so the build skill can use it.

A later change to a confirmed spec goes through the same steps in small form: read the
affected code, close the decisions with the user, update the tests, rerun step 5, and
confirm again.
