#!/usr/bin/env bash
# Private SPM dependency resolved on an agent with no git credentials.
cd "$GITHUB_WORKSPACE/ios/PrivateDep"
export GIT_TERMINAL_PROMPT=0
swift package resolve
