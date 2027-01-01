#!/usr/bin/env bash
# Control run: simulator build without signing must succeed.
cd "$GITHUB_WORKSPACE/ios"
xcodebuild -project FIApp.xcodeproj -scheme FIApp -configuration Debug \
  -sdk iphonesimulator -destination 'generic/platform=iOS Simulator' \
  build CODE_SIGNING_ALLOWED=NO
