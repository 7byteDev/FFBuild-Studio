#!/usr/bin/env bash
# ANSI color is enabled only for terminal output; honor NO_COLOR.
setup_colors() {
    if [[ -t 1 && -z "${NO_COLOR:-}" && "${TERM:-dumb}" != dumb ]]; then
        CYAN=$'\033[1;36m'; GREEN=$'\033[1;32m'; YELLOW=$'\033[1;33m'
        RED=$'\033[1;31m'; PURPLE=$'\033[1;35m'; DIM=$'\033[2m'; RESET=$'\033[0m'
    else
        CYAN= GREEN= YELLOW= RED= PURPLE= DIM= RESET=
    fi
}
logo() {
    printf '%s' "$CYAN"
    cat <<'ART'
  ______ ______   ____  _    _ _____ _      _____
 |  ____|  ____| |  _ \| |  | |_   _| |    |  __ \
 | |__  | |__    | |_) | |  | | | | | |    | |  | |
 |  __| |  __|   |  _ <| |  | | | | | |    | |  | |
 | |    | |      | |_) | |__| |_| |_| |____| |__| |
 |_|    |_|      |____/ \____/|_____|______|_____/
ART
    printf '%s%s%s  |  %sBtbN · Docker · 7byte.dev%s\n' "$RESET" "$PURPLE" "STUDIO" "$DIM" "$RESET"
    printf '%s%s%s\n\n' "$DIM" "https://7byte.dev/  ·  v0.1.0-alpha" "$RESET"
}
info(){ printf '%s[INFO]%s %s\n' "$CYAN" "$RESET" "$*"; }
ok(){ printf '%s[ OK ]%s %s\n' "$GREEN" "$RESET" "$*"; }
warn(){ printf '%s[WARN]%s %s\n' "$YELLOW" "$RESET" "$*" >&2; }
err(){ printf '%s[FAIL]%s %s\n' "$RED" "$RESET" "$*" >&2; }
die(){ err "$*"; exit 1; }
choose_language() {
    local input
    echo "Select language / Sprache wählen / Dil seçin"
    printf '  %s[1]%s English (Default)\n  %s[2]%s Deutsch\n  %s[3]%s Türkçe\n' "$CYAN" "$RESET" "$CYAN" "$RESET" "$CYAN" "$RESET"
    while true; do
        read -r -p '[1-3, Enter=1] > ' input || return 1
        case "${input:-1}" in 1) LANGUAGE=en; break;; 2) LANGUAGE=de; break;; 3) LANGUAGE=tr; break;; *) echo "Invalid / Ungültig / Geçersiz";; esac
    done
    export LANGUAGE
}
choose() {
    local title="$1"; shift
    local i value
    printf '\n%s%s%s\n' "$CYAN" "$title" "$RESET"
    for ((i=1;i<=$#;i++)); do printf '  %s[%d]%s %s\n' "$PURPLE" "$i" "$RESET" "${!i}"; done
    while true; do
        read -r -p "$(msg select) [1-$#] > " value || return 1
        if [[ "$value" =~ ^[1-9][0-9]*$ && ${#value} -le 3 ]] && (( value <= $# )); then CHOICE="$value"; return 0; fi
        warn "$(msg invalid)"
    done
}
confirm() {
    local question="$1" default="${2:-no}" answer
    [[ "${ASSUME_YES:-0}" == 1 ]] && return 0
    local prompt='[y/N]'
    [[ "$default" == yes ]] && prompt='[Y/n]'
    read -r -p "$question $prompt " answer || return 1
    if [[ -z "$answer" ]]; then [[ "$default" == yes ]]; return; fi
    case "${answer,,}" in y|yes|j|ja|e|evet) return 0;; *) return 1;; esac
}
