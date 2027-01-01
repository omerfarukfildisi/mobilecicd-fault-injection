#!/usr/bin/env bash
# App Store export of an archive with no distribution certificate or profile on the agent.
cd "$GITHUB_WORKSPACE/ios"
xcodebuild -exportArchive -archivePath build/FIApp.xcarchive \
  -exportOptionsPlist ExportOptions.plist -exportPath build/export
