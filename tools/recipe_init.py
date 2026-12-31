#!/usr/bin/env python3
"""Generate a review-required BtbN CMake/Autotools overlay recipe with pinned source."""
import argparse
import re
import shlex
from pathlib import Path


def generate(name, repo, commit, system, flags, min_version, depends):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name):
        raise ValueError("Invalid FFmpeg configure feature name")
    if not re.fullmatch(r"https://[A-Za-z0-9._/-]+", repo):
        raise ValueError("Repository must be an explicit HTTPS Git URL")
    if not re.fullmatch(r"[0-9a-fA-F]{40}", commit):
        raise ValueError("A fully reviewed 40-character Git commit is mandatory")
    if not 800 <= min_version <= 9999:
        raise ValueError("Minimum FFmpeg version code must be >= 800")
    if any(not re.fullmatch(r"[a-zA-Z0-9_./-]+", d) for d in depends):
        raise ValueError("Invalid BtbN stage dependency")
    args = " ".join(shlex.quote(x) for x in flags)
    recipe = f'''#!/bin/bash
# Generated STARTER recipe; review target compatibility, licensing, pkg-config
# metadata and dependency stage names before qualification with a real build.
SCRIPT_REPO={shlex.quote(repo)}
SCRIPT_COMMIT={shlex.quote(commit.lower())}
ffbuild_enabled() {{
    (( $(ffbuild_ffver) >= {min_version} )) || return -1
    return 0
}}
'''
    if depends:
        recipe += "ffbuild_depends() {\n    echo " + " ".join(shlex.quote(d) for d in depends) + "\n}\n"
    if system == "cmake":
        recipe += f'''ffbuild_dockerbuild() {{
    cmake -S . -B studio-build -G Ninja \\
      -DCMAKE_TOOLCHAIN_FILE="$FFBUILD_CMAKE_TOOLCHAIN" \\
      -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$FFBUILD_PREFIX" \\
      -DCMAKE_INSTALL_LIBDIR=lib -DBUILD_SHARED_LIBS=OFF {args}
    cmake --build studio-build --parallel "$(nproc)"
    DESTDIR="$FFBUILD_DESTDIR" cmake --install studio-build
}}
'''
    else:
        recipe += f'''ffbuild_dockerbuild() {{
    if [[ ! -x ./configure ]]; then autoreconf -fi; fi
    ./configure --host="$FFBUILD_TOOLCHAIN" --prefix="$FFBUILD_PREFIX" \\
      --disable-shared --enable-static {args}
    make -j"$(nproc)"
    make DESTDIR="$FFBUILD_DESTDIR" install
}}
'''
    recipe += f'''ffbuild_configure() {{ echo --enable-{name}; }}
ffbuild_unconfigure() {{
    (( $(ffbuild_ffver) >= {min_version} )) || return 0
    echo --disable-{name}
}}
'''
    return recipe


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--feature", required=True)
    p.add_argument("--repo", required=True)
    p.add_argument("--commit", required=True)
    p.add_argument("--system", required=True, choices=("cmake", "autotools"))
    p.add_argument("--flag", action="append", default=[])
    p.add_argument("--depends", action="append", default=[])
    p.add_argument("--min-version", type=int, default=800)
    p.add_argument("--overlay", required=True, type=Path)
    args = p.parse_args()
    try:
        text = generate(args.feature, args.repo, args.commit, args.system, args.flag, args.min_version, args.depends)
        target = args.overlay / "scripts.d" / f"50-studio-{args.feature}.sh"
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("x", encoding="utf-8") as fh:
            fh.write(text)
        target.chmod(0o755)
        print(f"Created {target}. REVIEW AND CROSS-BUILD TEST REQUIRED.")
    except (OSError, ValueError) as exc:
        p.exit(2, f"{exc}\n")
