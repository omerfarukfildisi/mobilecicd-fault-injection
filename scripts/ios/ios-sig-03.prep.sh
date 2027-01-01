#!/usr/bin/env bash
set -euo pipefail
cd "$GITHUB_WORKSPACE/ios"
xcodebuild -project FIApp.xcodeproj -scheme FIApp -configuration Release \
  -destination 'generic/platform=iOS' -archivePath build/FIApp.xcarchive archive \
  CODE_SIGNING_ALLOWED=NO
