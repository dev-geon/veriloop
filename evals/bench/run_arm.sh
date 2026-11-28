#!/bin/bash
# Behavioral benchmark: implement a task's docs/spec.md, then grade with hidden tests.
# usage: evals/bench/run_arm.sh <build|solo> <ledger|slots|cache> [out_dir]
# Set PLUGIN_DIR to load an unreleased checkout (e.g. PLUGIN_DIR=$PWD).
# Needs `claude` on PATH and a python3 with pytest. Uses real model calls.
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
arm=$1; task=$2; OUT=${3:-${TMPDIR:-/tmp}/veriloop-bench}
W=$OUT/$arm-$task; rm -rf "$W"; mkdir -p "$OUT"; cp -R "$HERE/tasks/$task/repo" "$W"
cd "$W" && git init -q && git add -A && git -c user.name=bench -c user.email=bench@local commit -qm base
printf '{"worker": "sonnet", "reviewer": "inherit"}\n' > .veriloop.json
COMMON="The specification docs/spec.md is already confirmed by the user and its tests are the acceptance tests; do not interview or ask questions. Acceptance check: python3 -m pytest -q tests. Work fully autonomously until done."
case $arm in
  build) P="/veriloop:build $COMMON"; EXTRA=() ;;
  solo)  P="Implement docs/spec.md. $COMMON Do not use any skills or subagents."; EXTRA=(--disallowedTools Skill Agent Task) ;;
  *) echo "unknown arm: $arm" >&2; exit 2 ;;
esac
[ -n "${PLUGIN_DIR:-}" ] && EXTRA+=(--plugin-dir "$PLUGIN_DIR")
start=$(date +%s)
claude -p "$P" --output-format json --permission-mode bypassPermissions ${EXTRA[@]+"${EXTRA[@]}"} > "$OUT/$arm-$task.claude.json" 2> "$OUT/$arm-$task.err"
end=$(date +%s)
cd "$HERE/tasks/$task" && REPO="$W" python3 -m pytest -q -p no:cacheprovider hidden > "$OUT/$arm-$task.hidden.txt" 2>&1
echo "{\"arm\":\"$arm\",\"task\":\"$task\",\"seconds\":$((end-start))}" > "$OUT/$arm-$task.meta.json"
tail -1 "$OUT/$arm-$task.hidden.txt"
