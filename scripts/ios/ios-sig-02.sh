#!/usr/bin/env bash
# Automatic signing without -allowProvisioningUpdates and no matching profile installed.
cd "$GITHUB_WORKSPACE/ios"
xcodebuild -project FIApp.xcodeproj -scheme FIApp -configuration Release \
  -destination 'generic/platform=iOS' -archivePath build/FIApp.xcarchive archive \
  CODE_SIGN_STYLE=Automatic DEVELOPMENT_TEAM=ABCDE12345
