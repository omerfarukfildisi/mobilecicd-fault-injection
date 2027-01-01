#!/usr/bin/env bash
# Automatic signing on an agent with no Apple developer account configured.
cd "$GITHUB_WORKSPACE/ios"
xcodebuild -project FIApp.xcodeproj -scheme FIApp -configuration Release \
  -destination 'generic/platform=iOS' -archivePath build/FIApp.xcarchive archive \
  CODE_SIGN_STYLE=Automatic DEVELOPMENT_TEAM=ABCDE12345
