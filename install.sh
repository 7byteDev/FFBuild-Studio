#!/usr/bin/env bash
# FFBuild Studio - host prerequisite installer.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
# shellcheck source=lib/i18n.sh
source "$ROOT/lib/i18n.sh"
source "$ROOT/lib/ui.sh"
source "$ROOT/lib/platform.sh"
LANGUAGE=en; ASSUME_YES=0; no_launch=0; check=0; specified=0
while (($#)); do
  case "$1" in
    --lang) [[ $# -ge 2 ]] || exit 2; LANGUAGE="$2"; specified=1; shift 2;;
    --yes) ASSUME_YES=1; shift;;
    --no-launch) no_launch=1; shift;;
    --check) check=1; no_launch=1; shift;;
    -h|--help) echo "Usage: ./install.sh [--lang en|de|tr] [--yes] [--check] [--no-launch]"; exit 0;;
    *) echo "Unknown option: $1" >&2; exit 2;;
  esac
done
[[ "$LANGUAGE" =~ ^(en|de|tr)$ ]] || { echo "Invalid language"; exit 2; }
setup_colors; logo
if ((specified == 0)) && [[ -t 0 ]]; then choose_language || exit 1; fi
export LANGUAGE
if ((check)); then doctor; exit $?; fi
install_requirements
if ((no_launch == 0)); then exec "$ROOT/ffbuild" --lang "$LANGUAGE"; fi
