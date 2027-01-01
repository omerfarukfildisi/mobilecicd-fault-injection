#!/usr/bin/env bash
set -euo pipefail
dir="$RUNNER_TEMP/fi-cert"; mkdir -p "$dir"; cd "$dir"
openssl req -x509 -newkey rsa:2048 -nodes -keyout key.pem -out cert.pem -days 365 \
  -subj "/CN=Apple Distribution: FI Example (ABCDE12345)"
openssl pkcs12 -export -legacy -inkey key.pem -in cert.pem -out dist.p12 -passout pass:fi-correct-pass \
  || openssl pkcs12 -export -inkey key.pem -in cert.pem -out dist.p12 -passout pass:fi-correct-pass
security create-keychain -p fi-keychain-pass fi-build.keychain
security unlock-keychain -p fi-keychain-pass fi-build.keychain
