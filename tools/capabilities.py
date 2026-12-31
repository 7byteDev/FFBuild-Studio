#!/usr/bin/env python3
"""Strict FFmpeg capability policy, recipe discovery and compile-time verification."""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POLICY = ROOT / "config" / "capabilities.json"
TARGETS = ("linux64", "linuxarm64", "win64", "winarm64")
PROFILES = ("essentials", "full", "nonfree", "lgpl")


def policy():
    return json.loads(POLICY.read_text(encoding="utf-8"))


def required(profile, p):
    # The essentials profile is a minimum requirement; upstream GPL may include more.
    base = list(p["essential"])
    if profile == "lgpl":
        base = [x for x in base if x not in {"libx264", "libx265"}]
    if profile in ("full", "nonfree"):
        base += p["full_additional"]
    if profile == "nonfree":
        base += p["nonfree_additional"]
    return list(dict.fromkeys(base + p["hardware"]))


def macros_for(feature, p):
    return p["verification"].get(feature, ["CONFIG_" + feature.upper().replace("-", "_")])


def applicable(feature, target, p):
    reason = p["platform_exceptions"].get(target, {}).get(feature)
    if reason is None:
        return "required", ""
    if feature in p["intrinsic_platform_na"] and target.startswith("linux"):
        return "not-applicable", reason
    return "exception", reason


def read_macros(directory):
    values = {}
    sources = []
    for name in ("config.h", "config_components.h", "config.mak"):
        path = directory / name
        if not path.is_file():
            continue
        sources.append(name)
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            m = re.match(r"^\s*#\s*define\s+(CONFIG_[A-Z0-9_]+)\s+([01])\b", line)
            if m:
                values[m.group(1)] = m.group(2) == "1"
                continue
            m = re.match(r"^\s*(CONFIG_[A-Z0-9_]+)\s*=\s*(yes|no|1|0)\s*$", line)
            if m:
                values[m.group(1)] = m.group(2) in ("yes", "1")
    if not sources:
        raise ValueError("No FFmpeg configuration evidence found (config.h/config_components.h/config.mak)")
    return values, sources


def scan_recipes(root):
    paths = sorted((root / "scripts.d").rglob("*.sh"))
    found = {}
    for path in paths:
        text = path.read_text(encoding="utf-8", errors="replace")
        for match in re.finditer(r"(?<![\w-])--enable-([a-z0-9][a-z0-9_-]*)\b", text):
            found.setdefault(match.group(1), []).append(str(path.relative_to(root)))
    return found


def audit(profile, target, directory, mode, allow_exceptions=False):
    p = policy()
    if mode == "recipes":
        found = scan_recipes(directory)
        sources = []
    else:
        found, sources = read_macros(directory)
    rows = []
    for feature in required(profile, p):
        kind, reason = applicable(feature, target, p)
        # First check actual evidence even if an architectural exception is known.
        # If custom recipes have resolved an exception, post-build can pass it.
        if mode == "recipes":
            evidence = found.get(feature, [])
            status = "recipe-found" if evidence else "recipe-missing"
            if feature in p["hardware"] and not evidence:
                # Some native hardware components are configure autodetected.
                status = "auto-detect-pending"
            if kind == "not-applicable":
                status = "not-applicable"
            elif kind == "exception" and not evidence:
                status = "platform-exception" if allow_exceptions else "blocked-platform"
            # A discovered but disabled recipe is not positive evidence of compatibility.
        else:
            expected = macros_for(feature, p)
            evidence = [macro for macro in expected if found.get(macro) is True]
            status = "verified" if len(evidence) == len(expected) else "missing"
            if status != "verified":
                if kind == "not-applicable":
                    status = "not-applicable"
                elif kind == "exception":
                    status = "platform-exception" if allow_exceptions else "blocked-platform"
        rows.append({"feature": feature, "category": "hardware" if feature in p["hardware"] else "library",
                     "status": status, "reason": reason, "evidence": evidence})
    failures = [r for r in rows if r["status"] in ("recipe-missing", "missing", "blocked-platform")]
    exceptions = [r for r in rows if r["status"] == "platform-exception"]
    result = ("FAIL" if failures else
              "PASS_WITH_EXCEPTIONS" if exceptions else
              "PRECHECK_ONLY" if mode == "recipes" else "PASS")
    return {"schema": 1, "profile": profile, "target": target, "mode": mode,
            "result": result, "configuration_sources": sources, "features": rows,
            "failures": len(failures), "exceptions": len(exceptions)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("recipes", "compiled", "sample", "list"))
    parser.add_argument("--profile", choices=PROFILES, default="full")
    parser.add_argument("--target", choices=TARGETS, default="linux64")
    parser.add_argument("--directory", type=Path)
    parser.add_argument("--allow-platform-exceptions", action="store_true")
    parser.add_argument("--json", type=Path)
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args()
    if args.mode == "list":
        print("\n".join(required(args.profile, policy())))
        return 0
    if args.mode == "sample":
        p = policy()
        sample = p["sample_audit"]
        remaining = sorted(set(p["full_additional"]) - set(sample["enabled"]) - set(sample["explicitly_disabled"]))
        print(json.dumps(dict(sample, not_observed=remaining), indent=2))
        return 0
    if not args.directory:
        parser.error("--directory is required")
    try:
        report = audit(args.profile, args.target, args.directory, args.mode, args.allow_platform_exceptions)
    except (OSError, ValueError) as exc:
        print(f"Audit error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if not args.quiet:
        for row in report["features"]:
            print(f"{row['status']:<22} {row['feature']:<19} {row['reason']}")
        print(f"{report['result']}: {report['failures']} failed, {report['exceptions']} platform exceptions")
    return 1 if report["failures"] else 0


if __name__ == "__main__":
    sys.exit(main())
