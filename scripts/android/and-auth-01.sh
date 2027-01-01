#!/usr/bin/env bash
# Private Maven dependency fetched with a revoked registry token.
cd "$GITHUB_WORKSPACE/android"
export FI_PRIVATE_DEP=1 FI_MAVEN_USER=fi-ci-bot FI_MAVEN_TOKEN=ghp_revokedToken000000000000000000000000
gradle :app:assembleDebug --no-daemon
