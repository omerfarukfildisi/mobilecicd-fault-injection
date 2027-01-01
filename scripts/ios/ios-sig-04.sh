#!/usr/bin/env bash
# Distribution certificate import with a stale P12 password secret.
security import "$RUNNER_TEMP/fi-cert/dist.p12" -k fi-build.keychain -P "fi-old-pass" -T /usr/bin/codesign
