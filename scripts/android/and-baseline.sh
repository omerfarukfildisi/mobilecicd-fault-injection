#!/usr/bin/env bash
# Control run: debug build must succeed.
cd "$GITHUB_WORKSPACE/android"
gradle :app:assembleDebug --no-daemon
