#!/usr/bin/env bash
# Private SPM dependency resolved with a revoked access token.
cd "$GITHUB_WORKSPACE/ios/PrivateDep"
export GIT_TERMINAL_PROMPT=0
token="ghp_$(openssl rand -hex 18)"
git config --global url."https://x-access-token:${token}@github.com/".insteadOf "https://github.com/"
swift package resolve
