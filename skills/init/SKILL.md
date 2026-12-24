---
name: init
description: >
  Set up Veriloop in the current repository by choosing the worker and reviewer models,
  and optionally the reasoning effort each runs at, and writing `.veriloop.json`.
  Required once per repository: the spec, build, and review skills run this first
  whenever `.veriloop.json` is missing. Use when the user asks to set up, initialize, or
  change Veriloop's models or their effort ("veriloop 설정", "init 해줘", "작업자 모델
  바꿔줘", "리뷰어 추론 수준 높여줘").
---

# Init

Veriloop splits work by cost: the session model makes decisions and checks, a cheaper
**worker** model writes the code, and a **reviewer** model reviews specs and risky
changes. This skill records which models fill those two roles and, when the user wants
one, the reasoning effort each role's subagent runs at.

## Ask

If the user already gave the models (for example `worker=sonnet reviewer=opus`), use
them. Otherwise ask one question covering both roles, recommendation first:

| Role | Does | Recommended model | Recommended effort |
|---|---|---|---|
| `worker` | Implements the confirmed spec and fixes failing tests | `sonnet` | none |
| `reviewer` | Reviews the spec and tests before confirmation; reviews high-risk changes | `inherit` (the session model) | none |

Accept `inherit` or a model name the host can run for a subagent. When the host can
tell which models are available, check the answer before writing; otherwise keep the
user's value and say it was not checked. Never substitute a different model silently.

Effort is optional. With none, the role's subagent runs at its usual effort, which is
what Veriloop did before 1.2.0. Set one only when the user chooses it, and accept a
level the host can pass to a subagent (for example `low`, `medium`, `high`). Check it
the way you check a model, and never substitute a different level silently.

## Write

Write `.veriloop.json` at the repository root. A role with no effort is a model name:

```json
{
  "worker": "sonnet",
  "reviewer": "inherit"
}
```

A role with an effort is an object. `model` is required and takes the same values as
the plain form; `effort` is the level:

```json
{
  "worker": { "model": "sonnet", "effort": "medium" },
  "reviewer": { "model": "inherit", "effort": "high" }
}
```

The two forms can be mixed, one per role. Keep a role as a plain model name while it
has no effort.

If the file exists, change only what the user asked to change. The file is a shared
team decision and is meant to be committed; do not edit ignore files. Everyone who uses
the file needs Veriloop 1.2.0 or later once a role is written as an object.

Report the two roles with their models and efforts in the user's language. When this
skill was run because another Veriloop skill needed it, return to that skill and
continue its work.
