#!/usr/bin/env bash
# Google Play service account whose key was deleted in the cloud console.
cd "$GITHUB_WORKSPACE/android"
fastlane run google_play_track_version_codes package_name:com.example.fi.app track:internal json_key:"$RUNNER_TEMP/play-service-account.json"
