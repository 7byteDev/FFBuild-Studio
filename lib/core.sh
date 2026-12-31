#!/usr/bin/env bash
UPSTREAM_URL="https://github.com/FFmpeg-Builds/FFmpeg-Builds.git"
VERSION="${VERSION:-}"; TARGET_OS=linux; ARCH=amd64; PROFILE=full; LINKAGE=static
CUSTOM_NAME=; DEBUG=0; ALLOW_EXCEPTIONS=0; TRY_RECIPES=0; OVERLAY_DIR=; ALLOW_REPLACE=0
REF=master; UPSTREAM_DIR=; WORKSPACE="${FFBUILD_WORKSPACE:-${XDG_DATA_HOME:-$HOME/.local/share}/ffbuild-studio}"
ASSUME_YES=0
mkdir_workspace() {
    mkdir -p -- "$WORKSPACE"
    WORKSPACE=$(cd "$WORKSPACE" && pwd -P)
    mkdir -p -- "$WORKSPACE/builds" "$WORKSPACE/cache"
}
source_dir() { if [[ -n "$UPSTREAM_DIR" ]]; then printf '%s\n' "$UPSTREAM_DIR"; else printf '%s\n' "$WORKSPACE/upstream"; fi; }
valid_ref() { [[ "$1" != -* && "$1" =~ ^[[:alnum:]][[:alnum:]_./-]*$ && "$1" != *..* && "$1" != *//* ]] && git check-ref-format "refs/heads/$1" >/dev/null 2>&1; }
sync_upstream() {
    mkdir_workspace
    [[ -z "$UPSTREAM_DIR" ]] || { err "--upstream-dir is read-only; update that checkout yourself"; return 1; }
    valid_ref "$REF" || { err "Invalid upstream ref: $REF"; return 1; }
    local src="$WORKSPACE/upstream" tmp
    if [[ ! -d "$src" ]]; then
        tmp=$(mktemp -d "$WORKSPACE/.clone-XXXXXX") || return 1
        if ! git clone --filter=blob:none --depth 1 --no-checkout "$UPSTREAM_URL" "$tmp"; then
            warn "Clone failed; temporary directory retained at $tmp"; return 1
        fi
        if ! git -C "$tmp" fetch --depth 1 origin "$REF" || ! git -C "$tmp" checkout --detach FETCH_HEAD; then return 1; fi
        mv -- "$tmp" "$src" || return 1
        printf '%s\n' "$UPSTREAM_URL" > "$WORKSPACE/.managed-upstream"
    else
        [[ -f "$WORKSPACE/.managed-upstream" ]] || { err "Refusing to modify non-managed upstream"; return 1; }
        [[ "$(git -C "$src" remote get-url origin)" == "$UPSTREAM_URL" ]] || { err "Unexpected upstream remote"; return 1; }
        [[ -z "$(git -C "$src" status --porcelain --untracked-files=normal)" ]] || { err "Managed upstream has local changes. Use a separate --upstream-dir."; return 1; }
        git -C "$src" fetch --depth 1 origin "$REF" || return 1
        git -C "$src" checkout --detach FETCH_HEAD || return 1
    fi
    ok "BtbN: $(git -C "$src" rev-parse HEAD)"
}
ensure_source() {
    local src; src=$(source_dir)
    if [[ -d "$src" ]] && git -C "$src" rev-parse --verify HEAD >/dev/null 2>&1; then
        [[ -f "$src/build.sh" && -f "$src/makeimage.sh" && -d "$src/variants" ]] || { err "Not a BtbN checkout: $src"; return 1; }
        return 0
    fi
    if [[ -n "$UPSTREAM_DIR" ]]; then err "Invalid --upstream-dir: $src"; return 1; fi
    info "$(msg not_synced)"
    sync_upstream
}
available_versions() {
    local src; src=$(source_dir)
    python3 - "$src" <<'PY'
import pathlib,re,sys
path=pathlib.Path(sys.argv[1])/"addins"
versions=[]
for p in path.glob("*.sh"):
    m=re.fullmatch(r"(\d+)\.(\d+)",p.stem)
    if m and int(m[1])>=8:
        versions.append((int(m[1]),int(m[2]),p.stem))
for _,__,v in sorted(versions, reverse=True):
    print(v)
PY
}
valid_name() { [[ -z "$1" || "$1" =~ ^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$ ]] && [[ "$1" != *..* ]]; }
variant_for() {
    local variant=gpl
    case "$PROFILE" in nonfree) variant=nonfree;; lgpl) variant=lgpl;; esac
    [[ "$LINKAGE" == shared ]] && variant+="-shared"
    printf '%s\n' "$variant"
}
targets_for() {
    local -a oses=() arches=()
    case "$TARGET_OS" in linux) oses=(linux);; windows) oses=(win);; multi) oses=(linux win);; *) return 1;; esac
    case "$ARCH" in amd64) arches=(64);; arm64) arches=(arm64);; both) arches=(64 arm64);; *) return 1;; esac
    local o a
    for o in "${oses[@]}"; do for a in "${arches[@]}"; do printf '%s\n' "$o$a"; done; done
}
validate_plan() {
    [[ "$VERSION" == master || "$VERSION" =~ ^([89]|[1-9][0-9]+)\.[0-9]+$ ]] || { err "FFmpeg version must be >=8.0 (branch) or master"; return 1; }
    [[ "$TARGET_OS" =~ ^(linux|windows|multi)$ ]] || { err "Invalid target OS"; return 1; }
    [[ "$ARCH" =~ ^(amd64|arm64|both)$ ]] || { err "Invalid architecture"; return 1; }
    [[ "$PROFILE" =~ ^(essentials|full|nonfree|lgpl)$ ]] || { err "Invalid profile"; return 1; }
    [[ "$LINKAGE" =~ ^(static|shared)$ ]] || { err "Invalid linkage"; return 1; }
    valid_name "$CUSTOM_NAME" || { err "Invalid build name. Use 1–64 ASCII letters, digits, dot, underscore or hyphen; no path separators."; return 1; }
}
check_upstream_matrix() {
    local src variant target
    src=$(source_dir); variant=$(variant_for)
    if [[ "$VERSION" != master && ! -f "$src/addins/$VERSION.sh" ]]; then
        err "Upstream does not expose version addin $VERSION. Run sync / versions."; return 1
    fi
    while IFS= read -r target; do
        [[ -f "$src/variants/$target-$variant.sh" ]] || { err "Target/variant unsupported by checkout: $target/$variant"; return 1; }
    done < <(targets_for)
}
print_plan() {
    validate_plan || return 1
    local variant target
    variant=$(variant_for)
    printf '\n%s%s%s\n' "$CYAN" "$(msg preview)" "$RESET"
    printf 'FFmpeg:  %s\nProfile: %s\nVariant: %s\nName:    %s\nDebug:   %s\n' "$VERSION" "$PROFILE" "$variant" "${CUSTOM_NAME:-BtbN default}" "$DEBUG"
    printf 'GPU:     required where supported\nAudit:   strict; platform exceptions: %s\n' "$ALLOW_EXCEPTIONS"
    printf 'Targets:\n'
    while IFS= read -r target; do
        printf '  %s• %s%s → %s\n' "$PURPLE" "$target" "$RESET" "$variant"
    done < <(targets_for)
    [[ -z "$OVERLAY_DIR" ]] || printf 'Overlay: %s\n' "$OVERLAY_DIR"
    printf '%s\n' "$(msg strict)"
}
clone_job() {
    local src="$1" dest="$2" revision="$3"
    git clone --quiet --no-hardlinks --no-checkout -- "$src" "$dest" || return 1
    git -C "$dest" checkout --quiet --detach "$revision" || return 1
}
apply_overlay() {
    local dest="$1" overlay="$OVERLAY_DIR"
    local -a args=()
    [[ -z "$overlay" ]] && { echo none; return 0; }
    ((ALLOW_REPLACE)) && args+=(--allow-replace)
    python3 "$ROOT/tools/overlay.py" "$overlay" "$dest" "${args[@]}"
}
audit_jobs() {
    validate_plan || return 1
    ensure_source || return 1
    check_upstream_matrix || return 1
    local src target rc=0 dir hash
    src=$(source_dir)
    dir=$(mktemp -d "$WORKSPACE/.audit-XXXXXX") || return 1
    clone_job "$src" "$dir/source" "$(git -C "$src" rev-parse HEAD)" || return 1
    hash=$(apply_overlay "$dir/source") || return 1
    local -a opts=()
    ((ALLOW_EXCEPTIONS)) && opts+=(--allow-platform-exceptions)
    while IFS= read -r target; do
        printf '\n%s%s%s\n' "$CYAN" "$target / $PROFILE" "$RESET"
        python3 "$ROOT/tools/capabilities.py" recipes --profile "$PROFILE" --target "$target" --directory "$dir/source" --json "$dir/$target.json" "${opts[@]}" || rc=1
    done < <(targets_for)
    info "Audit report: $dir (overlay: $hash)"
    return "$rc"
}
write_manifest() {
    local job="$1" target="$2" variant="$3" commit="$4" hash="$5" status="$6" message="$7"
    python3 "$ROOT/tools/manifest.py" "$job" --profile "$PROFILE" --variant "$variant" --target "$target" --version "$VERSION" --commit "$commit" --overlay-hash "$hash" --status "$status" --message "$message" --custom-name "$CUSTOM_NAME"
}
capture_artifacts() {
    local src="$1" dest="$2" f base final
    mkdir -p "$dest"
    shopt -s nullglob
    local -a candidates=("$src/artifacts/"*.zip "$src/artifacts/"*.tar.xz "$src/artifacts/"*.tar.gz "$src/artifacts/"*.7z)
    (("${#candidates[@]}")) || { err "No archive produced by BtbN"; return 1; }
    for f in "${candidates[@]}"; do
        [[ -f "$f" && ! -L "$f" ]] || return 1
        base=$(basename -- "$f")
        final="$base"
        if [[ -n "$CUSTOM_NAME" ]]; then
            if [[ "$base" == ffmpeg-* ]]; then final="$CUSTOM_NAME-${base#ffmpeg-}"; else final="$CUSTOM_NAME-$base"; fi
        fi
        [[ ! -e "$dest/$final" ]] || { err "Artifact collision: $final"; return 1; }
        cp -- "$f" "$dest/$final" || return 1
    done
}
run_job() {
    local target="$1" run_dir="$2" commit="$3" variant="$4" src="$5"
    local job="$run_dir/$target-$variant" checkout hash result
    mkdir -p "$job/evidence" "$job/artifacts"
    checkout="$job/source"
    local log="$job/build.log"
    local -a auditopts=() addins=()
    ((ALLOW_EXCEPTIONS)) && auditopts+=(--allow-platform-exceptions)
    [[ "$VERSION" == master ]] || addins+=("$VERSION")
    ((DEBUG)) && addins+=(debug)
    local hash=none
    if ! clone_job "$src" "$checkout" "$commit"; then write_manifest "$job" "$target" "$variant" "$commit" "$hash" FAIL "Source checkout failed"; return 1; fi
    if ! hash=$(apply_overlay "$checkout"); then write_manifest "$job" "$target" "$variant" "$commit" none FAIL "Overlay failed"; return 1; fi
    # The static recipe scan is intentionally conservative: it must never be represented as proof of compiled support.
    if ! python3 "$ROOT/tools/capabilities.py" recipes --profile "$PROFILE" --target "$target" --directory "$checkout" --json "$job/evidence/recipe-audit.json" "${auditopts[@]}" | tee "$log"; then
        if ((TRY_RECIPES == 0)); then
            write_manifest "$job" "$target" "$variant" "$commit" "$hash" FAIL "Recipe audit failed; add reviewed overlays or validate recipe detection"
            warn "$(msg missing)"; return 1
        fi
        warn "Proceeding with unresolved recipe hints; compiled audit remains mandatory."
    fi
    if ! python3 "$ROOT/tools/capture.py" "$checkout/build.sh"; then
        write_manifest "$job" "$target" "$variant" "$commit" "$hash" FAIL "Upstream evidence adapter incompatible"; return 1
    fi
    bash -n "$checkout/build.sh" || { write_manifest "$job" "$target" "$variant" "$commit" "$hash" FAIL "Patched build script syntax"; return 1; }
    info "Docker image: $target / $variant / $VERSION"
    if ! (cd "$checkout" && bash ./makeimage.sh "$target" "$variant" "${addins[@]}") 2>&1 | tee -a "$log"; then
        write_manifest "$job" "$target" "$variant" "$commit" "$hash" FAIL "Docker image build failed"; return 1
    fi
    # Disable upstream output overrides to guarantee archive discovery; no global shell eval.
    if ! (cd "$checkout" && unset FFBUILD_OUTPUT_DIR FFMPEG_REPO_OVERRIDE GIT_BRANCH_OVERRIDE QUICKBUILD && export FFSTUDIO_AUDIT_DIR="$job/evidence" && bash ./build.sh "$target" "$variant" "${addins[@]}") 2>&1 | tee -a "$log"; then
        write_manifest "$job" "$target" "$variant" "$commit" "$hash" FAIL "FFmpeg compilation failed"; return 1
    fi
    if ! python3 "$ROOT/tools/capabilities.py" compiled --profile "$PROFILE" --target "$target" --directory "$job/evidence" --json "$job/evidence/compiled-audit.json" "${auditopts[@]}" | tee -a "$log"; then
        mkdir -p "$job/quarantine"
        capture_artifacts "$checkout" "$job/quarantine" || true
        write_manifest "$job" "$target" "$variant" "$commit" "$hash" FAIL "Compiled capability audit failed; archives kept in quarantine"
        return 1
    fi
    if ! capture_artifacts "$checkout" "$job/.artifact-stage"; then
        write_manifest "$job" "$target" "$variant" "$commit" "$hash" FAIL "Artifacts missing or collision"; return 1
    fi
    rmdir -- "$job/artifacts" || return 1
    mv -- "$job/.artifact-stage" "$job/artifacts" || return 1
    result=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["result"])' "$job/evidence/compiled-audit.json")
    write_manifest "$job" "$target" "$variant" "$commit" "$hash" "$result" "Compiled capability policy checked; physical GPU runtime not tested" || return 1
    ok "$result: $job/artifacts"
}
build_jobs() {
    validate_plan || return 1
    doctor || return 1
    mkdir_workspace || return 1
    ensure_source || return 1
    check_upstream_matrix || return 1
    print_plan || return 1
    confirm "$(msg confirm)" no || { warn "Canceled"; return 1; }
    local lock="$WORKSPACE/.build-lock"
    if ! mkdir "$lock" 2>/dev/null; then err "Workspace locked: $lock (only remove a stale lock after checking no build is active)"; return 1; fi
    # Run in subshell, release the workspace lock on exit, leave evidence intact.
    (
      trap 'rmdir -- "$lock" 2>/dev/null || true' EXIT
      trap 'exit 130' INT
      trap 'exit 143' TERM
      local src revision variant target run_dir rc=0
      src=$(source_dir); revision=$(git -C "$src" rev-parse HEAD) || exit 1
      variant=$(variant_for)
      run_dir=$(mktemp -d "$WORKSPACE/builds/${CUSTOM_NAME:-ffmpeg}-$(date -u +%Y%m%dT%H%M%SZ)-XXXXXX") || exit 1
      while IFS= read -r target; do
        if ! run_job "$target" "$run_dir" "$revision" "$variant" "$src"; then
            err "$target: $(msg failed)"; rc=1
        fi
      done < <(targets_for)
      info "Session: $run_dir"
      exit "$rc"
    )
}
show_history() {
    mkdir_workspace
    python3 - "$WORKSPACE/builds" <<'PY'
import json, pathlib,sys
rows=sorted(pathlib.Path(sys.argv[1]).glob("*/*/manifest.json"), reverse=True)
if not rows: print("No builds recorded.")
for p in rows:
    try:
        d=json.loads(p.read_text())
        print(f"{d['status']:<22} {d['version']:<8} {d['target']:<12} {d['variant']:<15} {p.parent}")
    except (OSError,ValueError,KeyError) as e: print(f"Unreadable manifest: {p}: {e}",file=sys.stderr)
PY
}
cache_info() {
    mkdir_workspace
    du -sh "$WORKSPACE" "$WORKSPACE/builds" "$WORKSPACE/cache" 2>/dev/null || true
    command -v docker >/dev/null && docker system df || true
    info "No Docker images, volumes, or unrelated caches are deleted automatically."
}
