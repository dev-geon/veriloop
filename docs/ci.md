# Running the acceptance tests in CI

Veriloop's acceptance tests are ordinary test files committed with the work, so the CI
the repository already has runs them with no extra setup. What Veriloop adds is a rule
CI can enforce: once a spec is confirmed, its acceptance tests may only grow.

## Run them

Nothing to configure: the tests live where the repository keeps its tests and use its
test runner. `IA.md` lists each test file next to the `AC-<n>` it covers.

## Guard them

To stop a later change from quietly weakening a confirmed acceptance test, list the
files in a CODEOWNERS entry or add a CI step that fails when they change without a
matching edit to their `IA.md`:

```sh
# fail if acceptance tests changed but no IA.md changed in the same diff
base=${BASE_REF:-origin/main}
changed=$(git diff --name-only "$base"...HEAD)
tests=$(grep -ho 'tests/[^ `|)]*' $(git ls-files '*IA.md') | sort -u)
if echo "$changed" | grep -qxF -f <(echo "$tests") && ! echo "$changed" | grep -q 'IA.md$'; then
  echo "Acceptance tests changed without a spec change" >&2; exit 1
fi
```

Adjust the `tests/` pattern to where the repository keeps tests. A spec change made
through `/veriloop:spec` updates `IA.md` and its tests together, so it passes this check.

## Behavioral benchmark

`evals/bench` runs real model calls and is meant for comparing workflow changes, not
for CI on every push. See `evals/bench/README.md`.
