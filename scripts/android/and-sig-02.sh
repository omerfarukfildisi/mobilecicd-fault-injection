#!/usr/bin/env bash
# Keystore store password secret is out of date.
cd "$GITHUB_WORKSPACE/android"
export FI_KEYSTORE="$RUNNER_TEMP/fi-release.jks" FI_STORE_PASS=fi-old-store-pass FI_KEY_ALIAS=fi-release FI_KEY_PASS=fi-key-pass
gradle :app:assembleRelease --no-daemon
