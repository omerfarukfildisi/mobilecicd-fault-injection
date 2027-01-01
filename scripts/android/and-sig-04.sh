#!/usr/bin/env bash
# Key password secret does not match the key entry.
cd "$GITHUB_WORKSPACE/android"
export FI_KEYSTORE="$RUNNER_TEMP/fi-release.jks" FI_STORE_PASS=fi-store-pass FI_KEY_ALIAS=fi-release FI_KEY_PASS=fi-old-key-pass
gradle :app:assembleRelease --no-daemon
