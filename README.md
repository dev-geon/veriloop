<p align="center">
  <a href="./README.md"><img src="https://img.shields.io/badge/English-30363D?style=for-the-badge" alt="Read in English" /></a>
  <a href="./README.ko.md"><img src="https://img.shields.io/badge/한국어-30363D?style=for-the-badge" alt="한국어로 읽기" /></a>
</p>

# Veriloop

**Spec-first development** for Codex and Claude Code.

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
/veriloop:init     choose the worker and reviewer models  (required once per repository)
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

Each piece of work keeps three documents in one directory, all in Korean:

| File | Written by | Holds |
|---|---|---|
| `IA.md` | spec | purpose, scope, decisions, `AC-<n>` criteria, risk grade |
| `BUILD.md` | build | changed files, how it works, test cases, per-AC results, what is left |
| `REVIEW.md` | review | verdict, findings with evidence, lenses that passed, how findings were resolved |

### The spec is the contract

`/veriloop:spec` writes `IA.md` (in Korean) with purpose, scope, current and target
behavior, the decisions you made, `AC-<n>` acceptance criteria, and a **risk grade**. It
writes each criterion and edge case as a real test, checks that new-behavior tests fail
on today's code for the right reason, and has an independent reviewer look for missing
decisions and weak tests before you confirm. Once confirmed, the build may add tests but
never edit, skip, or weaken the acceptance tests.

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

### Codex

```bash
codex plugin marketplace add dev-geon/veriloop
codex plugin add veriloop@veriloop
```

### Claude Code

```text
/plugin marketplace add dev-geon/veriloop
/plugin install veriloop@veriloop
```

## Changes in 1.0.0

1.0.0 replaces the loop with spec-first development and breaks compatibility with 0.x.

- Skills are now `init`, `spec`, `build`, and `review`. `draft-spec`, `run-review-loop`,
  `veriloop`, `apply-review-findings`, and `initialize-review-loop` are removed.
- Acceptance tests are written and confirmed with the spec; the build cannot change them.
- The worker model implements; the session model checks with commands.
- Review runs once, only for high-risk changes, across five redefined lenses.
- Removed: strict blind mode, the findings ledger, the three-iteration loop, the final
  gate, run archives, JSON schemas, helper scripts, and progress records.
  `.agent-review/` is no longer used; configuration lives in `.veriloop.json`.

## Repository structure

```
skills/init     model setup
skills/spec     spec and acceptance tests (+ references/requirement-quality.md)
skills/build    implementation by the worker model
skills/review   five-lens review (+ references/)
evals/bench     behavioral benchmark with hidden tests
docs/ci.md      running the acceptance tests in CI
```

## License

MIT
