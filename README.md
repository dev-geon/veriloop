<p align="center">
  <a href="./README.md"><img src="https://img.shields.io/badge/English-30363D?style=for-the-badge" alt="Read in English" /></a>
  <a href="./README.ko.md"><img src="https://img.shields.io/badge/한국어-30363D?style=for-the-badge" alt="한국어로 읽기" /></a>
</p>

# Veriloop

**Spec-first development** for Claude Code.

Agents now implement well when they know exactly what to build. Veriloop spends its
effort there: it settles every decision with you and turns the agreed behavior into
acceptance tests before any code exists. A cheaper worker model then implements until
those tests pass, and only high-risk changes get a review.

<p align="center">
  <a href="https://github.com/dev-geon/veriloop/stargazers"><img src="https://img.shields.io/github/stars/dev-geon/veriloop?style=flat" alt="GitHub stars" /></a>
  <a href="https://github.com/dev-geon/veriloop/releases/latest"><img src="https://img.shields.io/github/v/release/dev-geon/veriloop?style=flat" alt="Latest release" /></a>
  <a href="https://github.com/dev-geon/veriloop/blob/main/LICENSE"><img src="https://img.shields.io/github/license/dev-geon/veriloop?style=flat" alt="MIT license" /></a>
</p>

## Workflow

```
/veriloop:init     choose the worker and reviewer models, and optionally their effort  (required once per repository)
/veriloop:spec     read the code → ask your decisions → IA.md + acceptance tests → you confirm
/veriloop:build    worker implements → tests pass → acceptance tests unchanged → review if high risk
/veriloop:review   five-lens review of any diff, standalone or from build
```

| Step | Who does it | Default model |
|---|---|---|
| Decisions, spec, acceptance tests | session | session model |
| Independent check of spec and tests | `reviewer` subagent | session model |
| Implementation and fixes | `worker` subagent | `sonnet` |
| Running tests, checking the diff | session | (commands only) |
| Review of high-risk changes | `reviewer` subagent | session model |

The first time any skill runs in a repository without `.veriloop.json`, it runs
`/veriloop:init` first.

`.veriloop.json` holds the two roles. A role is a model name, or a model with the
reasoning effort its subagent runs at:

```json
{
  "worker": { "model": "sonnet", "effort": "medium" },
  "reviewer": "inherit"
}
```

A role without `effort` runs at the subagent's usual effort.

Each piece of work keeps three documents in one directory, all in Korean:

| File | Written by | Holds |
|---|---|---|
| `IA.md` | spec | purpose, scope, decisions, `AC-<n>` criteria, risk grade |
| `BUILD.md` | build | changed files, how it works, test cases, per-AC results, what is left |
| `REVIEW.md` | review | verdict, reviewer model, findings with evidence, lenses that passed, what was not checked, how each finding was resolved |

### The spec is the contract

`/veriloop:spec` writes `IA.md` (in Korean) with purpose, scope, current and target
behavior, the decisions you made, `AC-<n>` acceptance criteria, and a **risk grade**. It
writes each criterion and edge case as a real test, checks that new-behavior tests fail
on today's code for the right reason, and has an independent reviewer look for missing
decisions and weak tests before you confirm. On confirmation, `IA.md` and the acceptance
tests are committed together. After that the build never edits, skips, or weakens the
acceptance test files, and puts any tests it adds in new files.

Acceptance criteria are one table, `| ID | 결과 | 종류 | 검증 |`. 종류 is `테스트`, `명령`,
`수동`, or `배포 후`, and each test carries its criterion in its name (`AC3_...`,
`test_ac3_...`). That fixed shape is what lets CI read the spec without a model.

### Risk grade decides the review

| Grade | When | Review at the end of build |
|---|---|---|
| 높음 (high) | money, data loss, security, stored formats, concurrency, public APIs, metered calls | one review |
| 보통 (medium) | behavior change fully reachable by the tests | only with `--review` |
| 낮음 (low) | local, easy to revert, fully tested | none |

### Five review lenses

1. **Consistency** — follows this repository's patterns and stays readable.
2. **Performance and cost** — no needless work, no metered calls that grow with data.
3. **Security** — input validation, authorization, secrets, data safety on failure.
4. **Spec fidelity** — no out-of-scope changes, no weakened tests, no unasked behavior.
5. **Compatibility** — callers, stored data, and APIs the tests do not reach still work.

## Why this shape

On the same three tasks (49 hidden tests), the 0.19.0 develop→review→fix loop, a
subagent with one review, and a single model working alone all scored 49/49; the loop
took about 9× the time and cost of working alone. Quality came from the spec, not from
repeated review. See [`evals/bench`](evals/bench/README.md).

## Install

```text
/plugin marketplace add dev-geon/veriloop
/plugin install veriloop@veriloop
```

## Changes in 1.2.0

1.2.0 lets each role carry a reasoning effort, and makes a review say what it did not
cover.

- A role in `.veriloop.json` can be an object, `{ "model": ..., "effort": ... }`. The
  `spec`, `build`, and `review` skills start that role's subagent at the given effort.
- A role written as a plain model name works as before, with no effort set. `init`
  recommends leaving effort unset.
- Once a role is written as an object, everyone who shares the file needs 1.2.0 or later.
- The worker is told to correct comments and in-scope documents that its change makes
  untrue, which reviews kept reporting as warnings.
- `REVIEW.md` names the reviewed target and the reviewer's model and effort, and has a
  `### 확인하지 못한 것` section for tests not run, data not seen, and paths not traced.
- `### 반영 결과` is a table with one row per finding (`지적 | 처리 | 확인`), followed by a
  `**리뷰 뒤에 바뀐 것**` line for changes the single review did not see. The
  `**미해결 Failed**: <n>` line and `scripts/check.py` are unchanged.

## Changes in 1.1.0

1.1.0 fixes the format of a few places in the spec and review documents so CI can check
them without a model.

- Acceptance criteria are one table, `| ID | 결과 | 종류 | 검증 |`. A `테스트` criterion
  names its test file; a `명령` criterion gives the exact command.
- Tests carry their criterion number in their name: `AC3_...`, `test_ac3_...`.
- On confirmation, `IA.md` and the acceptance tests are committed together. From then on
  an acceptance test file may change only in a commit that also changes its `IA.md`.
- The risk grade in `IA.md` starts with the line `**등급**: 높음`, and the applied-findings
  section of `REVIEW.md` starts with `**미해결 Failed**: 0`.
- Added `scripts/check.py`: `spec` checks the table and the test for each criterion,
  `guard` checks that acceptance tests changed only with their spec, and `docs` checks
  `BUILD.md` and the `REVIEW.md` of a high-risk change. The `spec` and `build` skills and
  CI use the same script. The helper scripts 1.0.0 removed kept the review loop's
  records; this one is for CI.
- An `IA.md` written with 1.0.0 can stay as it is. `guard` skips a spec with no table.

A GitHub Actions example is in [docs/ci.md](docs/ci.md).

## Changes in 1.0.0

1.0.0 replaces the loop with spec-first development and breaks compatibility with 0.x.

- Skills are now `init`, `spec`, `build`, and `review`. `draft-spec`, `run-review-loop`,
  `veriloop`, `apply-review-findings`, and `initialize-review-loop` are removed.
- Acceptance tests are written and confirmed with the spec; the build cannot change them.
- The worker model implements; the session model checks with commands.
- Review runs once, only for high-risk changes, across five redefined lenses.
- Codex support is dropped; Veriloop is a Claude Code plugin.
- Removed: strict blind mode, the findings ledger, the three-iteration loop, the final
  gate, run archives, JSON schemas, helper scripts, and progress records.
  `.agent-review/` is no longer used; configuration lives in `.veriloop.json`.

## Repository structure

```
skills/init     model setup
skills/spec     spec and acceptance tests (+ references/requirement-quality.md)
skills/build    implementation by the worker model
skills/review   five-lens review (+ references/)
scripts/check.py  model-free checks of specs, acceptance tests, and documents (skills and CI)
tests/          tests for check.py
evals/bench     behavioral benchmark with hidden tests
docs/ci.md      running the checks in CI
```

## License

MIT
