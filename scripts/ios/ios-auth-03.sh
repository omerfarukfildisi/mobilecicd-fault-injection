#!/usr/bin/env bash
# App Store Connect API key that is not registered (revoked) for the issuer.
cd "$GITHUB_WORKSPACE/ios"
export FI_ASC_KEY_ID="FI3K7Q2M9X"
export FI_ASC_ISSUER_ID="6e1f3a52-9c4b-4d2e-8f7a-1b2c3d4e5f60"
export FI_ASC_KEY_PATH="$RUNNER_TEMP/AuthKey_FI3K7Q2M9X.p8"
fastlane latest_build
