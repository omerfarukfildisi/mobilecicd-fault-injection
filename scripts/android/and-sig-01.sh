#!/usr/bin/env bash
# Release signing points to a keystore path that does not exist on the agent.
cd "$GITHUB_WORKSPACE/android"
export FI_KEYSTORE="$RUNNER_TEMP/keystores/release.jks" FI_STORE_PASS=fi-store-pass FI_KEY_ALIAS=fi-release FI_KEY_PASS=fi-key-pass
gradle :app:assembleRelease --no-daemon
