#!/usr/bin/env bash
# FFBuild Studio: small one-time host bootstrap; all interactive builds are Go.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
LANGUAGE="" YES=0 NO_LAUNCH=0 CHECK=0
while (($#)); do
 case "$1" in
 --lang) [[ $# -ge 2 ]] || exit 2; LANGUAGE="$2"; shift 2;;
 --yes) YES=1; shift;;
 --no-launch) NO_LAUNCH=1; shift;;
 --check) CHECK=1; shift;;
 --help|-h) echo "Usage: ./install.sh [--lang en|de|tr] [--yes] [--no-launch] [--check]"; exit 0;;
 *) echo "Unknown option: $1" >&2; exit 2;;
 esac
done
[[ -z "$LANGUAGE" || "$LANGUAGE" == en || "$LANGUAGE" == de || "$LANGUAGE" == tr ]] || exit 2
[[ "$(uname -s)" == Linux ]] || { echo "Linux host or WSL2 required." >&2; exit 1; }
case "$(uname -m)" in x86_64|amd64) arch=amd64;; aarch64|arm64) arch=arm64;; *) echo "Unsupported host architecture" >&2; exit 1;; esac
BIN="$ROOT/bin/ffbuild-linux-$arch"
if [[ -x "$BIN" && -f "$ROOT/bin/SHA256SUMS" ]]; then
 (cd "$ROOT/bin" && sha256sum -c SHA256SUMS >/dev/null) || { echo "Release binary checksum mismatch." >&2; exit 1; }
fi
id="$(awk -F= '$1=="ID"{gsub(/"/,"",$2);print $2}' /etc/os-release 2>/dev/null || true)"
root(){ if (( EUID == 0 )); then "$@"; else sudo "$@"; fi; }
msg(){ case "${LANGUAGE:-en}" in de) echo "$2";; tr) echo "$3";; *) echo "$1";; esac; }
if [[ -z "$LANGUAGE" && -x "$BIN" && -t 0 && "$CHECK" == 0 ]]; then
 LANGUAGE="$("$BIN" --root "$ROOT" --language-only)"
elif [[ -z "$LANGUAGE" && -t 0 && "$CHECK" == 0 ]]; then
 # Source-only clone, before Go exists. Release ZIP uses the real Go language screen.
 printf '\033[1;36mFF BUILD STUDIO\033[0m · 7byte.dev\nSelect language / Sprache wählen / Dil seçin\n[1] English (Default)\n[2] Deutsch\n[3] Türkçe\n'
 read -r -p '[1-3, Enter=1] > ' q; case "$q" in 2) LANGUAGE=de;; 3) LANGUAGE=tr;; *) LANGUAGE=en;; esac
else LANGUAGE="${LANGUAGE:-en}"; fi
if [[ "$CHECK" == 1 ]]; then
 [[ -x "$BIN" ]] && exec "$BIN" --root "$ROOT" --lang "$LANGUAGE" doctor
 echo "FFBuild binary not installed" >&2; exit 1
fi
need_go=0; [[ -x "$BIN" ]] || need_go=1
need_docker=0; command -v docker >/dev/null || need_docker=1
need_buildx=0; docker buildx version >/dev/null 2>&1 || need_buildx=1
if (( need_go || need_docker || need_buildx )); then
 msg "Missing host prerequisites will be installed from distribution repositories." "Fehlende Voraussetzungen werden aus Distributions-Paketquellen installiert." "Eksik gereksinimler dağıtım depolarından kurulacak."
 if (( ! YES )); then
  read -r -p "$(msg 'Install? [Y/n] ' 'Installieren? [J/n] ' 'Kurulsun mu? [E/h] ')" q
  case "${q,,}" in n|no|nein|h|hayır) exit 1;; esac
 fi
 case "$id" in
  ubuntu|debian|linuxmint|pop|raspbian)
   root apt-get update
   if (( need_go )); then root apt-get install -y golang-go ca-certificates; fi
   if (( need_docker )); then root apt-get install -y docker.io; fi
   if (( need_buildx )); then
    if apt-cache show docker-buildx >/dev/null 2>&1; then root apt-get install -y docker-buildx
    elif apt-cache show docker-buildx-plugin >/dev/null 2>&1; then root apt-get install -y docker-buildx-plugin
    else echo "Docker Buildx missing from package sources. Install official Docker Buildx plugin." >&2; exit 1; fi
   fi ;;
  fedora|rhel|centos|rocky|almalinux|ol)
   if (( need_go )); then root dnf install -y golang ca-certificates; fi
   if (( need_docker )); then root dnf install -y moby-engine || root dnf install -y docker-ce docker-ce-cli containerd.io; fi
   if (( need_buildx )); then root dnf install -y docker-buildx || root dnf install -y docker-buildx-plugin; fi ;;
  arch|manjaro|endeavouros)
   # No auto full system updates, avoid partial upgrade on an outdated system.
   if (( need_go )); then root pacman -S --needed --noconfirm go ca-certificates; fi
   if (( need_docker )); then root pacman -S --needed --noconfirm docker; fi
   if (( need_buildx )); then root pacman -S --needed --noconfirm docker-buildx; fi ;;
  opensuse*|sles)
   if (( need_go )); then root zypper --non-interactive install go ca-certificates; fi
   if (( need_docker )); then root zypper --non-interactive install docker; fi
   if (( need_buildx )); then root zypper --non-interactive install docker-buildx; fi ;;
  *) echo "Unsupported package manager. Install Go >=1.22, Docker and Buildx manually." >&2; exit 1;;
 esac
fi
if (( need_go )); then
 gov="$(go version 2>/dev/null || true)"
 [[ "$gov" =~ go1\.([0-9]+) ]] && (( BASH_REMATCH[1] >= 22 )) || { echo "Go >=1.22 required; install from https://go.dev/dl/" >&2; exit 1; }
 mkdir -p "$ROOT/bin"
 (cd "$ROOT" && GOTOOLCHAIN=local CGO_ENABLED=0 go build -buildvcs=false -mod=readonly -trimpath -o "$BIN.tmp" ./cmd/ffbuild)
 mv "$BIN.tmp" "$BIN"
fi
if ! docker info >/dev/null 2>&1; then
 if command -v systemctl >/dev/null && [[ -d /run/systemd/system ]] && ! grep -qi microsoft /proc/sys/kernel/osrelease; then
  root systemctl enable --now docker.service || true
 fi
fi
if ! "$BIN" --root "$ROOT" --lang "$LANGUAGE" doctor; then
 msg "Docker is not usable. Start its daemon and configure access (no automatic group changes)." "Docker ist nicht nutzbar. Daemon und Berechtigungen prüfen (keine automatische Gruppenänderung)." "Docker kullanılamıyor. Hizmeti ve erişimi kontrol edin (grup otomatik değiştirilmez)."
 exit 1
fi
if (( ! NO_LAUNCH )); then exec "$BIN" --root "$ROOT" --lang "$LANGUAGE"; fi
