---
name: init
description: >
  Set up Veriloop in the current repository by choosing the worker and reviewer models
  and writing `.veriloop.json`. Required once per repository: the spec, build, and
  review skills run this first whenever `.veriloop.json` is missing. Use when the user
  asks to set up, initialize, or change Veriloop's models ("veriloop 설정", "init 해줘",
  "작업자 모델 바꿔줘").
---

# Init

Veriloop splits work by cost: the session model makes decisions and checks, a cheaper
**worker** model writes the code, and a **reviewer** model reviews specs and risky
changes. This skill records which models fill those two roles.

## Ask

If the user already gave the models (for example `worker=sonnet reviewer=opus`), use
them. Otherwise ask one question covering both roles, recommendation first:

| Role | Does | Recommended |
|---|---|---|
| `worker` | Implements the confirmed spec and fixes failing tests | `sonnet` |
| `reviewer` | Reviews the spec and tests before confirmation; reviews high-risk changes | `inherit` (the session model) |

Accept `inherit` or a model name the host can run for a subagent. When the host can
tell which models are available, check the answer before writing; otherwise keep the
user's value and say it was not checked. Never substitute a different model silently.

## Write

Write `.veriloop.json` at the repository root:

```json
{
  "worker": "sonnet",
  "reviewer": "inherit"
}
```

If the file exists, change only what the user asked to change. The file is a shared
team decision and is meant to be committed; do not edit ignore files.

Report the two roles and their models in the user's language. When this skill was run
because another Veriloop skill needed it, return to that skill and continue its work.
