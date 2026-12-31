#!/usr/bin/env python3
"""Opt-in physical GPU smoke tests; never silently fall back to CPU."""
import argparse
import json
import subprocess
from pathlib import Path


def run(binary, backend, device, timeout):
    common = [str(binary), "-hide_banner", "-nostdin", "-loglevel", "error", "-f", "lavfi",
              "-i", "testsrc2=size=320x240:rate=30", "-frames:v", "30"]
    if backend == "vaapi":
        # A render node is explicit: never select a GPU silently.
        if not device:
            return dict(backend=backend, status="SKIPPED", detail="VAAPI requires --device /dev/dri/renderD128")
        args = common[:5] + ["-vaapi_device", device] + common[5:] + ["-vf", "format=nv12,hwupload", "-c:v", "h264_vaapi"]
    elif backend == "qsv":
        args = common + ["-vf", "format=nv12", "-c:v", "h264_qsv"]
    elif backend == "amf":
        args = common + ["-vf", "format=nv12", "-c:v", "h264_amf"]
    else:
        args = common + ["-c:v", "h264_nvenc"]
    args += ["-f", "null", "-"]
    try:
        proc = subprocess.run(args, capture_output=True, text=True, timeout=timeout, check=False)
        return {"backend": backend, "status": "PASS" if proc.returncode == 0 else "FAIL",
                "returncode": proc.returncode, "detail": proc.stderr[-3000:]}
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"backend": backend, "status": "FAIL", "detail": str(exc)}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--binary", required=True, type=Path)
    p.add_argument("--backend", required=True, choices=("nvenc", "qsv", "amf", "vaapi"))
    p.add_argument("--device", help="Explicit VAAPI render device")
    p.add_argument("--timeout", type=int, default=60)
    args = p.parse_args()
    report = run(args.binary.resolve(), args.backend, args.device, args.timeout)
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report["status"] == "PASS" else 1)
