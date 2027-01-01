#!/usr/bin/env bash
# Runs a scenario step, keeps its full console output and exit code.
# Usage: scripts/capture.sh <scenario-id> <script> [args...]
id="$1"; shift
out="${FI_OUT_DIR:-$GITHUB_WORKSPACE/out}"
mkdir -p "$out"
set +e
bash "$@" 2>&1 | tee "$out/$id.log"
rc=${PIPESTATUS[0]}
echo "$rc" > "$out/$id.rc"
exit "$rc"
