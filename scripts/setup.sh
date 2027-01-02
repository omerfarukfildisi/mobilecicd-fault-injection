#!/usr/bin/env bash
# Prepares the workspace for one case: builds the project, applies the case's
# preparation and copies its step to a fixed path. Prints nothing unless
# something fails, so neither the scenario id nor the preparation reaches the
# job log.
# Usage: scripts/setup.sh <case>
set -euo pipefail

log="$(mktemp)"
exec 3>&1
trap 'rc=$?; if [ "$rc" -ne 0 ]; then cat "$log" >&3; fi' EXIT
exec >"$log" 2>&1

read -r id platform limit < <(python3 - "$1" <<'PY'
import json, sys
s = next(s for s in json.load(open("scenarios.json")) if s["case"] == sys.argv[1])
print(s["id"], s["platform"], s.get("step_timeout_minutes", 20))
PY
)

src="scripts/$platform"
bash "$src/prepare.sh"
if [ -f "$src/$id.prep.sh" ]; then bash "$src/$id.prep.sh"; fi
cp "$src/$id.sh" "$RUNNER_TEMP/step.sh"
if [ -f "$src/$id.previous.sh" ]; then cp "$src/$id.previous.sh" "$RUNNER_TEMP/previous.sh"; fi
echo "limit=$limit" >> "$GITHUB_OUTPUT"
