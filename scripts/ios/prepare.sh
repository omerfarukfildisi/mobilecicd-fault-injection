#!/usr/bin/env bash
set -euo pipefail
cd "$GITHUB_WORKSPACE/ios"
command -v xcodegen >/dev/null || brew install xcodegen
xcodegen generate
