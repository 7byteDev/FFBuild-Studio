#!/usr/bin/env python3
"""Record actual artifacts, checksums, source revisions and verification status."""
import argparse
import hashlib
import json
import os
from pathlib import Path


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as fd:
        for chunk in iter(lambda: fd.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def write_manifest(directory, args):
    artifact_dir = directory / "artifacts"
    files = sorted((p for p in artifact_dir.glob("*") if p.is_file() and not p.is_symlink()), key=lambda p:p.name)
    rows = [{"file": p.name, "sha256": sha256(p), "bytes": p.stat().st_size} for p in files]
    audit_file = directory / "evidence" / "compiled-audit.json"
    audit = json.loads(audit_file.read_text()) if audit_file.is_file() else None
    commit_path = directory / "evidence" / "ffmpeg-commit.txt"
    if args.status in ("PASS", "PASS_WITH_EXCEPTIONS"):
        if not rows or not audit or audit["result"] != args.status or not commit_path.is_file():
            raise ValueError("Cannot declare success without artifacts, FFmpeg commit and matching compiled audit")
    obj = {"schema": 1, "status": args.status, "profile": args.profile, "variant": args.variant,
           "target": args.target, "version": args.version, "btbn_commit": args.commit,
           "ffmpeg_commit": commit_path.read_text().strip() if commit_path.is_file() else None,
           "custom_name": args.custom_name or None, "overlay_sha256": args.overlay_hash, "artifacts": rows, "audit": audit,
           "hardware_runtime_verified": False, "message": args.message}
    temp = directory / ".manifest.tmp"
    temp.write_text(json.dumps(obj, indent=2) + "\n")
    os.replace(temp, directory / "manifest.json")
    (directory / "SHA256SUMS").write_text("".join(f"{r['sha256']}  artifacts/{r['file']}\n" for r in rows))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    for field in ("profile", "variant", "target", "version", "commit", "overlay-hash", "status"):
        p.add_argument(f"--{field}", required=True)
    p.add_argument("--custom-name", default="")
    p.add_argument("--message", default="")
    args = p.parse_args()
    write_manifest(args.directory, args)
