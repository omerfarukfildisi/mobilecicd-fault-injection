#!/usr/bin/env bash
# Key alias in the signing config does not exist in the keystore.
cd "$GITHUB_WORKSPACE/android"
export FI_KEYSTORE="$RUNNER_TEMP/fi-release.jks" FI_STORE_PASS=fi-store-pass FI_KEY_ALIAS=upload-key FI_KEY_PASS=fi-key-pass
gradle :app:assembleRelease --no-daemon
