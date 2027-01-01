#!/usr/bin/env bash
# Private SPM dependency resolved with a revoked access token.
cd "$GITHUB_WORKSPACE/ios/PrivateDep"
export GIT_TERMINAL_PROMPT=0
git config --global url."https://x-access-token:ghp_revokedToken000000000000000000000000@github.com/".insteadOf "https://github.com/"
swift package resolve
