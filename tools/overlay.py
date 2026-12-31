#!/usr/bin/env python3
"""Copy an explicitly trusted local BtbN overlay into a disposable checkout."""
import argparse
import hashlib
import shutil
import subprocess
from pathlib import Path

ALLOWED = ("scripts.d", "patches", "addins", "variants")
IGNORED = {".gitkeep", ".keep", "README.md"}


def apply(overlay, destination, allow_replace=False):
    if not overlay.is_dir():
        raise ValueError(f"Overlay not found: {overlay}")
    root = destination.resolve()
    manifest = hashlib.sha256()
    files = []
    for section in ALLOWED:
        base = overlay / section
        if base.is_symlink():
            raise ValueError(f"Symlinks not allowed in overlay: {base}")
        if not base.exists():
            continue
        for path in sorted(base.rglob("*")):
            if path.is_symlink():
                raise ValueError(f"Symlinks not allowed in overlay: {path}")
            if not path.is_file() or path.name in IGNORED:
                continue
            rel = path.relative_to(overlay)
            dest = root / rel
            if root not in dest.resolve().parents:
                raise ValueError(f"Overlay path escapes checkout: {rel}")
            if dest.exists() and not allow_replace:
                raise ValueError(f"Overlay would replace upstream file: {rel}; pass --allow-replace after review")
            if path.suffix == ".sh":
                subprocess.run(["bash", "-n", str(path)], check=True)
            payload = path.read_bytes()
            manifest.update(str(rel).encode() + b"\0" + hashlib.sha256(payload).digest())
            files.append((path, dest))
    for path, dest in files:
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, dest)
        if path.suffix == ".sh":
            dest.chmod(dest.stat().st_mode | 0o111)
    return manifest.hexdigest() if files else "none"


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("overlay", type=Path)
    p.add_argument("destination", type=Path)
    p.add_argument("--allow-replace", action="store_true")
    args = p.parse_args()
    try:
        print(apply(args.overlay, args.destination, args.allow_replace))
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        p.exit(2, f"Overlay error: {exc}\n")
