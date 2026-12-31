#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
: "${FFMPEG_BRANCH:?Set FFMPEG_BRANCH to an available release branch >= 8.0}"
./ffbuild --yes build --version "$FFMPEG_BRANCH" --os multi --arch amd64 --profile full --link static "$@"
