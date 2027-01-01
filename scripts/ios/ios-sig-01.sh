#!/usr/bin/env bash
# Manual signing references a provisioning profile that is not installed.
cd "$GITHUB_WORKSPACE/ios"
xcodebuild -project FIApp.xcodeproj -scheme FIApp -configuration Release \
  -destination 'generic/platform=iOS' -archivePath build/FIApp.xcarchive archive \
  CODE_SIGN_STYLE=Manual DEVELOPMENT_TEAM=ABCDE12345 \
  CODE_SIGN_IDENTITY="Apple Distribution" PROVISIONING_PROFILE_SPECIFIER="FI AppStore Profile"
