#!/usr/bin/env bash
detect_host() {
    HOST_KERNEL=$(uname -s)
    HOST_ARCH=$(uname -m)
    HOST_DISTRO=unknown; HOST_PRETTY="$HOST_KERNEL"
    if [[ -r /etc/os-release ]]; then
        # Read OS release as data only; do not execute arbitrary shell syntax.
        HOST_DISTRO=$(awk -F= '$1=="ID"{gsub(/"/,"",$2);print $2}' /etc/os-release)
        HOST_PRETTY=$(sed -n 's/^PRETTY_NAME=//p' /etc/os-release | sed 's/^"//;s/"$//')
    fi
    HOST_WSL=no
    [[ -r /proc/sys/kernel/osrelease ]] && grep -qi microsoft /proc/sys/kernel/osrelease && HOST_WSL=yes
    PACKAGE_MANAGER=unknown
    case "$HOST_DISTRO" in
      ubuntu|debian|linuxmint|pop|raspbian) PACKAGE_MANAGER=apt;;
      fedora|rhel|centos|rocky|almalinux|ol) PACKAGE_MANAGER=dnf;;
      arch|manjaro|endeavouros) PACKAGE_MANAGER=pacman;;
      opensuse*|sles) PACKAGE_MANAGER=zypper;;
    esac
}
doctor() {
    local failures=0 cmd
    detect_host
    printf '\n%s%s%s\n' "$CYAN" "$(msg host)" "$RESET"
    info "OS: $HOST_PRETTY  |  Arch: $HOST_ARCH  |  Package manager: $PACKAGE_MANAGER  |  WSL: $HOST_WSL"
    if [[ "$HOST_KERNEL" != Linux ]]; then warn "Docker Linux host/WSL2 required"; failures=$((failures+1)); fi
    if ((BASH_VERSINFO[0] < 4)); then err "Bash >= 4 required"; failures=$((failures+1)); fi
    if command -v python3 >/dev/null 2>&1 && ! python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3,8) else 1)'; then
        err "Python >= 3.8 required"; failures=$((failures+1))
    fi
    for cmd in bash git python3 docker; do
        if command -v "$cmd" >/dev/null 2>&1; then ok "$cmd"; else err "$cmd"; failures=$((failures+1)); fi
    done
    if command -v docker >/dev/null 2>&1; then
        if docker info >/dev/null 2>&1; then ok "Docker daemon"; else warn "$(msg docker_access)"; failures=$((failures+1)); fi
        if docker buildx version >/dev/null 2>&1; then ok "Docker Buildx"; else err "Docker Buildx"; failures=$((failures+1)); fi
    fi
    if command -v df >/dev/null 2>&1; then
        local diskpath="${WORKSPACE:-.}" available
        [[ -d "$diskpath" ]] || diskpath=.
        df -h "$diskpath" 2>/dev/null | tail -1 || true
        available=$(df -Pk "$diskpath" 2>/dev/null | awk 'NR==2{print $4}')
        if [[ "$available" =~ ^[0-9]+$ ]] && ((available < 52428800)); then
            warn "Less than 50 GiB free on workspace filesystem; full multi-target builds may need more."
        fi
    fi
    if [[ -r /proc/meminfo ]]; then awk '/^MemTotal:/{printf "RAM: %.1f GiB\n",$2/1048576;exit}' /proc/meminfo; fi
    command -v nproc >/dev/null 2>&1 && printf 'CPU: %s logical cores\n' "$(nproc)"
    if ((failures)); then return 1; fi
    ok "$(msg ready)"
}
as_root(){
    if (( EUID == 0 )); then "$@"; else command -v sudo >/dev/null 2>&1 || die "sudo is required"; sudo "$@"; fi
}
install_requirements() {
    detect_host
    [[ "$HOST_KERNEL" == Linux ]] || die "$(msg unsupported)"
    [[ "$PACKAGE_MANAGER" != unknown ]] || die "$(msg unsupported)"
    if doctor; then return 0; fi
    confirm "$(msg install)" yes || die "Installation canceled"
    info "$(msg installed)"
    # Install only the base tools if needed, plus Docker/Buildx from distribution repositories.
    # Never remove existing Docker installations, change groups, or overwrite repository config.
    local base_missing=0
    command -v git >/dev/null && command -v python3 >/dev/null || base_missing=1
    case "$PACKAGE_MANAGER" in
      apt)
        as_root apt-get update
        ((base_missing == 0)) || as_root apt-get install -y git python3 ca-certificates
        if ! command -v docker >/dev/null; then as_root apt-get install -y docker.io; fi
        if ! docker buildx version >/dev/null 2>&1; then
          local candidate found=0
          for candidate in docker-buildx docker-buildx-plugin; do
            if apt-cache show "$candidate" >/dev/null 2>&1; then
              if as_root apt-get install -y "$candidate"; then found=1; break; fi
            fi
          done
          ((found)) || warn "Docker Buildx package not available in enabled APT repositories."
        fi ;;
      dnf)
        ((base_missing == 0)) || as_root dnf install -y git python3 ca-certificates
        if ! command -v docker >/dev/null; then as_root dnf install -y moby-engine || as_root dnf install -y docker-ce docker-ce-cli containerd.io; fi
        if ! docker buildx version >/dev/null 2>&1; then as_root dnf install -y docker-buildx || as_root dnf install -y docker-buildx-plugin || true; fi ;;
      pacman)
        # Avoid partial upgrades. Existing systems must be updated by their administrator.
        ((base_missing == 0)) || as_root pacman -S --needed --noconfirm git python ca-certificates
        if ! command -v docker >/dev/null; then as_root pacman -S --needed --noconfirm docker; fi
        if ! docker buildx version >/dev/null 2>&1; then as_root pacman -S --needed --noconfirm docker-buildx; fi ;;
      zypper)
        ((base_missing == 0)) || as_root zypper --non-interactive install git python3 ca-certificates
        if ! command -v docker >/dev/null; then as_root zypper --non-interactive install docker; fi
        if ! docker buildx version >/dev/null 2>&1; then as_root zypper --non-interactive install docker-buildx || true; fi ;;
    esac
    if ! docker info >/dev/null 2>&1; then
        if [[ "$HOST_WSL" == no ]] && command -v systemctl >/dev/null && [[ -d /run/systemd/system ]]; then
            as_root systemctl enable --now docker.service || warn "Could not start Docker service"
        fi
    fi
    if ! doctor; then
        warn "$(msg docker_access)"
        warn "See docs/INSTALL.md. Start Docker or use a properly configured non-root/rootless daemon. Existing group membership is unchanged."
        return 1
    fi
    ok "$(msg install_done)"
}
