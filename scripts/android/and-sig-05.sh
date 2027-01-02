#!/usr/bin/env bash
# Keystore restored from a secret is corrupted (bad base64 decode).
cd "$GITHUB_WORKSPACE/android"
head -c 2048 /dev/urandom > "$RUNNER_TEMP/app-release.jks"
export FI_KEYSTORE="$RUNNER_TEMP/app-release.jks" FI_STORE_PASS=fi-store-pass FI_KEY_ALIAS=fi-release FI_KEY_PASS=fi-key-pass
gradle :app:assembleRelease --no-daemon
