#!/usr/bin/env bash
set -euo pipefail
command -v fastlane >/dev/null || sudo gem install fastlane --no-document
openssl ecparam -name prime256v1 -genkey -noout -out "$RUNNER_TEMP/ec.pem"
openssl pkcs8 -topk8 -nocrypt -in "$RUNNER_TEMP/ec.pem" -out "$RUNNER_TEMP/AuthKey_FI3K7Q2M9X.p8"
