#!/usr/bin/env bash
set -euo pipefail
keytool -genkeypair -noprompt -storetype JKS -keystore "$RUNNER_TEMP/fi-release.jks" \
  -storepass fi-store-pass -keypass fi-key-pass -alias fi-release \
  -keyalg RSA -keysize 2048 -validity 3650 -dname "CN=FI Example, O=FI, C=TR"
