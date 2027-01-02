#!/usr/bin/env bash
# Google Play service account whose key was deleted in the cloud console.
cd "$GITHUB_WORKSPACE/android"
head -c 1024 /dev/urandom > "$RUNNER_TEMP/app-release.aab"
fastlane run upload_to_play_store package_name:com.example.fi.app track:internal aab:"$RUNNER_TEMP/app-release.aab" \
  validate_only:true json_key:"$RUNNER_TEMP/play-service-account.json"
