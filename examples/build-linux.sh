#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
: "${FFMPEG_BRANCH:?Set FFMPEG_BRANCH to an available branch >= 8.0}"
./ffbuild --yes build --version "$FFMPEG_BRANCH" --os linux --arch amd64 --profile essentials
