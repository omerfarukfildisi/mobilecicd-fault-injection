#!/usr/bin/env bash
# Google Play service account whose key was deleted in the cloud console.
cd "$GITHUB_WORKSPACE/android"
fastlane run validate_play_store_json_key json_key:"$RUNNER_TEMP/play-service-account.json"
