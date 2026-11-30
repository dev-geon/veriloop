# Running Veriloop's checks in CI

Veriloop's acceptance tests are ordinary test files committed with the work, so the CI
the repository already has runs them with no extra setup. What Veriloop adds is three
checks CI can enforce without a model, all in one script, `scripts/check.py`:

| Command | Fails when |
|---|---|
| `check.py spec <IA.md>` | the acceptance table is malformed, a listed test file is missing, or a `테스트` criterion has no test named for it |
| `check.py guard` | an acceptance test file changed in a commit that did not also change its `IA.md` |
| `check.py docs <IA.md>` | `BUILD.md` is missing, or the risk grade is `높음` and `REVIEW.md` is missing or records an unresolved `Failed` finding |

The script uses only the Python standard library and `git`. Exit code 0 means passed, 1
means a check failed, 2 means the check could not run.

## Run the tests

Nothing to configure: the tests live where the repository keeps its tests and use its
test runner. The 수용 기준 table in `IA.md` names the test file for each `AC-<n>`, and
each test carries its criterion in its name (`AC3_...`, `test_ac3_...`).

When the suite is green and `check.py spec` passes, every `테스트` criterion has a test
and that test passed.

## Guard the tests

Once a spec is confirmed, `IA.md` and its acceptance tests are committed together. From
then on a listed test file may change only in a commit that also changes its `IA.md`,
which is what a spec change through `/veriloop:spec` produces. `check.py guard` checks
every tracked `IA.md` this way, on any branch, before or after a merge.

- A commit that edits both `IA.md` and a test passes. It shows up in the pull request
  as a spec change; add a CODEOWNERS entry for `IA.md` when that needs a named reviewer.
- A spec with no acceptance table in the current format is skipped and counted.
- The guard needs full history. On a shallow clone it stops with exit code 2.

## GitHub Actions

Pin the plugin to a release tag or a commit SHA so a plugin update cannot change what
your CI enforces.

```yaml
name: veriloop
on: pull_request

jobs:
  check:
    runs-on: ubuntu-latest
    permissions:
      contents: read
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0          # the guard reads history
      - uses: actions/checkout@v4
        with:
          repository: dev-geon/veriloop
          ref: v1.1.0             # a tag or a commit SHA
          path: .veriloop
      - name: Acceptance tests unchanged since their spec
        run: python3 .veriloop/scripts/check.py guard
      - name: Specs and documents changed by this pull request
        env:
          BASE: origin/${{ github.base_ref }}
        run: |
          status=0
          while IFS= read -r spec; do
            python3 .veriloop/scripts/check.py spec "$spec" || status=1
            python3 .veriloop/scripts/check.py docs "$spec" || status=1
          done < <(git -c core.quotepath=off diff --name-only --diff-filter=d "$BASE"...HEAD -- 'IA.md' '*/IA.md')
          exit $status
```

Run the repository's own test job alongside this one; this workflow does not run tests.
`check.py spec <IA.md> --json` prints the parsed criteria when a later step needs the
`명령` criteria or the list of test files.

## Behavioral benchmark

`evals/bench` runs real model calls and is meant for comparing workflow changes, not
for CI on every push. See `evals/bench/README.md`.
