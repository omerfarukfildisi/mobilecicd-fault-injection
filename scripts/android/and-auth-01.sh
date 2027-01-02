#!/usr/bin/env bash
# Private Maven dependency fetched with a revoked registry token.
cd "$GITHUB_WORKSPACE/android"
token="ghp_$(openssl rand -hex 18)"
export FI_PRIVATE_DEP=1 FI_MAVEN_USER=fi-ci-bot FI_MAVEN_TOKEN=${token}
gradle :app:assembleDebug --no-daemon
