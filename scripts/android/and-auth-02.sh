#!/usr/bin/env bash
# Private Maven dependency fetched with no registry credentials configured.
cd "$GITHUB_WORKSPACE/android"
export FI_PRIVATE_DEP=1
gradle :app:assembleDebug --no-daemon
