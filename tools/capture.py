#!/usr/bin/env python3
"""Insert a fail-closed evidence capture into a disposable BtbN checkout."""
import argparse
import re
from pathlib import Path

MARK = "# FFBUILD_STUDIO_EVIDENCE_CAPTURE_V1"
BLOCK = r'''
# FFBUILD_STUDIO_EVIDENCE_CAPTURE_V1
if [[ -n "${FFSTUDIO_AUDIT_DIR:-}" ]]; then
    mkdir -p "$FFSTUDIO_AUDIT_DIR"
    test -s ffbuild/ffmpeg/config.h
    cp -- ffbuild/ffmpeg/config.h "$FFSTUDIO_AUDIT_DIR/config.h"
    if [[ -f ffbuild/ffmpeg/config_components.h ]]; then
        cp -- ffbuild/ffmpeg/config_components.h "$FFSTUDIO_AUDIT_DIR/config_components.h"
    fi
    if [[ -f ffbuild/ffmpeg/ffbuild/config.mak ]]; then
        cp -- ffbuild/ffmpeg/ffbuild/config.mak "$FFSTUDIO_AUDIT_DIR/config.mak"
    fi
    if [[ -f ffbuild/ffmpeg/ffbuild/config.log ]]; then
        cp -- ffbuild/ffmpeg/ffbuild/config.log "$FFSTUDIO_AUDIT_DIR/config.log"
    fi
    git -C ffbuild/ffmpeg rev-parse HEAD > "$FFSTUDIO_AUDIT_DIR/ffmpeg-commit.txt"
fi
'''


def inject(path):
    text = path.read_text(encoding="utf-8")
    if MARK in text:
        raise ValueError("Capture already applied; use a clean disposable checkout")
    matches = list(re.finditer(r"(?m)^\s*docker run[^\n]*\bbash /build\.sh\s*$", text))
    if len(matches) != 1:
        raise ValueError("Unsupported upstream build.sh layout: expected one docker run ... bash /build.sh anchor. Review the adapter.")
    m = matches[0]
    updated = text[:m.end()] + "\n" + BLOCK + text[m.end():]
    path.write_text(updated, encoding="utf-8")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("build_script", type=Path)
    args = p.parse_args()
    try:
        inject(args.build_script)
    except (OSError, ValueError) as exc:
        p.exit(2, f"Evidence adapter: {exc}\n")
