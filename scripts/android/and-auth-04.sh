#!/usr/bin/env bash
# Version bump pushed back to the repository with a revoked token.
cd "$GITHUB_WORKSPACE"
git config user.name "fi-ci-bot"
git config user.email "fi-ci-bot@users.noreply.github.com"
git checkout -b ci/version-bump
sed -i 's/versionCode = 1/versionCode = 2/' android/app/build.gradle.kts
git commit -am "Bump versionCode to 2"
git -c http.extraheader= push "https://x-access-token:ghp_revokedToken000000000000000000000000@github.com/${GITHUB_REPOSITORY}.git" ci/version-bump
