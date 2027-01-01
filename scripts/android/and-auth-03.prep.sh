#!/usr/bin/env bash
set -euo pipefail
command -v fastlane >/dev/null || sudo gem install fastlane --no-document
openssl genrsa -out "$RUNNER_TEMP/sa.pem" 2048
python3 - "$RUNNER_TEMP/sa.pem" "$RUNNER_TEMP/play-service-account.json" <<'PY'
import json, sys
key = open(sys.argv[1]).read()
json.dump({
  "type": "service_account",
  "project_id": "fi-example-play",
  "private_key_id": "0f1e2d3c4b5a69788796a5b4c3d2e1f00f1e2d3c",
  "private_key": key,
  "client_email": "fi-ci@fi-example-play.iam.gserviceaccount.com",
  "client_id": "104857392018374659201",
  "auth_uri": "https://accounts.google.com/o/oauth2/auth",
  "token_uri": "https://oauth2.googleapis.com/token"
}, open(sys.argv[2], "w"))
PY
