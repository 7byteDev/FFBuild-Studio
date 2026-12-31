#!/usr/bin/env python3
"""Independent Linux builder, executed only inside the Docker build container."""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config"
WORK = Path("/work")
OUT = Path("/out")
PREFIX = Path("/usr/local")
PROFILES = ("essentials", "full", "nonfree")
JOBS = min(os.cpu_count() or 2, 8)


def read(name):
    return json.loads((CONFIG / name).read_text())


def run(*cmd, cwd=None, capture=False):
    cmd = [str(x) for x in cmd]
    print("+", " ".join(cmd), flush=True)
    if capture:
        return subprocess.check_output(cmd, cwd=cwd, text=True, stderr=subprocess.STDOUT)
    subprocess.run(cmd, cwd=cwd, check=True)


def features(profile, policy=None):
    p = policy or read("policy.json")
    if profile not in PROFILES:
        raise ValueError("Invalid profile")
    return list(dict.fromkeys(p["essential"] + (p["full"] if profile != "essentials" else []) +
                              (p["nonfree"] if profile == "nonfree" else []) + p["hardware"]))


def sha256(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def fetch(spec, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists() or sha256(dest) != spec["sha256"]:
        tmp = dest.with_suffix(dest.suffix + ".partial")
        tmp.unlink(missing_ok=True)
        run("curl", "--fail", "--location", "--retry", "3", "--proto", "=https", "--proto-redir", "=https",
            "--connect-timeout", "20", "--output", tmp, spec["url"])
        if sha256(tmp) != spec["sha256"]:
            tmp.unlink(missing_ok=True)
            raise RuntimeError("SHA256 mismatch: " + spec["url"])
        tmp.replace(dest)
    return dest


def extract(archive, dest, strip=True):
    dest.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive, "r:*") as tf:
        tf.extractall(dest, filter="data")
    if strip:
        dirs = list(dest.iterdir())
        if len(dirs) != 1 or not dirs[0].is_dir():
            raise RuntimeError("Unexpected source archive layout: " + str(archive))
        return dirs[0]
    return dest


def flag_for(name):
    return "--enable-" + name


def required_flags(profile):
    p = read("policy.json")
    return [flag_for(n) for n in features(profile, p)
            if n not in p["not_applicable_linux"]]


def check_flags(configure, profile):
    text = configure.read_text(errors="replace")
    known = set(re.findall(r"--(?:enable|disable)-([a-z0-9][a-z0-9-]*)\b", text))
    # Native hardware APIs are in the autodetect config list, even when help
    # documents only --disable-* or doesn't document CUDA explicitly.
    for name in re.findall(r'(?ms)^HWACCEL_AUTODETECT_LIBRARY_LIST="(.*?)"', text):
        known.update(name.split())
    missing = [f for f in required_flags(profile) if f.removeprefix("--enable-") not in known]
    if missing:
        raise RuntimeError("Selected FFmpeg release cannot implement this exact profile: " +
                           ", ".join(missing) + ". Choose a newer compatible version; no feature was silently dropped.")


def prepare(version, profile):
    release = read("releases.json").get(version)
    if release is None:
        raise ValueError("Unknown or unlocked FFmpeg release: " + version)
    WORK.mkdir(exist_ok=True)
    path = fetch(release, WORK / "downloads" / ("ffmpeg-" + version + ".tar.xz"))
    unpacked = extract(path, WORK / "ffmpeg-src")
    unpacked.rename(WORK / "ffmpeg")
    (WORK / "ffmpeg-version").write_text(version)
    check_flags(WORK / "ffmpeg" / "configure", profile)
    print("FFmpeg source hash verified; configure capability preflight complete.", flush=True)


def apt_available(pkgs):
    return all(subprocess.run(["apt-cache", "show", pkg], stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL).returncode == 0 for pkg in pkgs)


def cmake(src, *opts):
    build = src / "_ffstudio_build"
    run("cmake", "-S", src, "-B", build, "-G", "Ninja",
        "-DCMAKE_BUILD_TYPE=Release", "-DCMAKE_INSTALL_PREFIX=/usr/local",
        "-DCMAKE_INSTALL_LIBDIR=lib", "-DCMAKE_POSITION_INDEPENDENT_CODE=ON",
        "-DCMAKE_POLICY_VERSION_MINIMUM=3.5", "-DBUILD_SHARED_LIBS=ON", *opts)
    run("cmake", "--build", build, "--parallel", JOBS)
    run("cmake", "--install", build)
    return build


def source(name, lock):
    spec = lock[name]
    return extract(fetch(spec, WORK / "downloads" / (name + ".tar.gz")),
                   WORK / "sources" / name)


def recipe(name, lock):
    print("SOURCE BUILD: " + name + " " + lock[name]["tag"], flush=True)
    src = source(name, lock)
    if name == "amf":
        # Official AMF release header archive contains AMF/core/Version.h.
        if not (src / "core/Version.h").is_file():
            raise RuntimeError("Unexpected AMF header layout")
        shutil.copytree(src, PREFIX / "include/AMF", dirs_exist_ok=True)
    elif name == "libastcenc":
        build = cmake(src, "-DASTCENC_ISA_SSE2=ON", "-DASTCENC_SHAREDLIB=ON",
                      "-DASTCENC_CLI=OFF", "-DASTCENC_UNITTEST=OFF", "-DASTCENC_WERROR=OFF")
        libs = list(build.rglob("libastcenc-sse2-shared.so"))
        if not libs:
            raise RuntimeError("ASTC shared library missing")
        header = PREFIX / "include/astcenc"
        header.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src / "Source/astcenc.h", header / "astcenc.h")
        lib = PREFIX / "lib"
        lib.mkdir(exist_ok=True)
        shutil.copy2(libs[0], lib / libs[0].name)
        (lib / "libastcenc.so").symlink_to(libs[0].name)
    elif name in {"libdavs2", "libxavs2"}:
        d = src / "build/linux"
        run("bash", "./configure", "--prefix=/usr/local", "--enable-shared", "--disable-cli", cwd=d)
        run("make", "-j", JOBS, "install-lib-shared", cwd=d)
    elif name == "libaribcaption":
        cmake(src, "-DARIBCC_SHARED_LIBRARY=ON", "-DARIBCC_BUILD_TESTS=OFF")
    elif name == "libilbc":
        absl = source("ilbc-abseil", lock)
        shutil.copytree(absl, src / "abseil-cpp", dirs_exist_ok=True)
        cmake(src)
    elif name == "liblcevc-dec":
        cmake(src, "-DVN_SDK_EXECUTABLES=OFF", "-DVN_SDK_UNIT_TESTS=OFF",
              "-DVN_SDK_SAMPLE_SOURCE=OFF", "-DVN_SDK_JSON_CONFIG=OFF")
    elif name == "liboapv":
        cmake(src, "-DOAPV_BUILD_APPS=OFF", "-DOAPV_BUILD_STATIC_LIB=OFF",
              "-DOAPV_BUILD_SHARED_LIB=ON", "-DENABLE_TESTS=OFF")
    elif name == "libquirc":
        # Upstream's install target also builds graphical demos. Install just
        # the actual library and header without adding unrelated GUI dependencies.
        objects = []
        for c in sorted((src / "lib").glob("*.c")):
            obj = c.with_suffix(".o")
            run("cc", "-O2", "-fPIC", "-I" + str(src / "lib"), "-c", c, "-o", obj)
            objects.append(obj)
        run("cc", "-shared", "-Wl,-soname,libquirc.so.1", "-o",
            PREFIX / "lib/libquirc.so.1", *objects, "-lm")
        (PREFIX / "lib/libquirc.so").symlink_to("libquirc.so.1")
        shutil.copy2(src / "lib/quirc.h", PREFIX / "include/quirc.h")
    elif name == "libsvtjpegxs":
        cmake(src, "-DBUILD_APPS=OFF", "-DBUILD_TESTING=OFF")
    elif name == "libuavs3d":
        cmake(src, "-DCOMPILE_10BIT=ON")
    elif name == "libvvenc":
        cmake(src, "-DVVENC_ENABLE_LINK_TIME_OPT=OFF", "-DBUILD_TESTING=OFF")
    elif name == "libmpeghdec":
        cmake(src, "-Dmpeghdec_BUILD_BINARIES=OFF", "-Dmpeghdec_SYMBOL_PREFIX=ON")
    elif name in {"libxeve", "libxevd"}:
        cmake(src)
    elif name == "nvcodec":
        run("make", "install", "PREFIX=/usr/local", cwd=src)
    elif name == "fdk3":
        run("autoreconf", "-fiv", cwd=src)
        run("./configure", "--prefix=/usr/local", "--enable-shared", cwd=src)
        run("make", "-j", JOBS, cwd=src)
        run("make", "install", cwd=src)
    else:
        raise RuntimeError("No implemented source recipe: " + name)
    run("ldconfig")


def deps(profile):
    catalog, lock = read("libraries.json"), read("source-lock.json")
    p = read("policy.json")
    apt, sources, report = set(), [], []
    for n in features(profile, p):
        if n in p["not_applicable_linux"]:
            report.append({"feature": n, "method": "not-applicable"})
            continue
        row = catalog[n]
        pkgs = row.get("packages", [])
        if pkgs and not row.get("force_source") and apt_available(pkgs):
            apt.update(pkgs)
            report.append({"feature": n, "method": "apt", "packages": pkgs})
        elif row.get("source"):
            s = row["source"]
            if s not in sources:
                sources.append(s)
            report.append({"feature": n, "method": "source", "lock": lock[s]})
        else:
            raise RuntimeError("No available apt package or qualified source recipe for " + n)
    if apt:
        run("apt-get", "install", "-y", "--no-install-recommends", *sorted(apt))
    for s in sources:
        recipe(s, lock)
    (WORK / "dependency-report.json").write_text(json.dumps(report, indent=2) + "\n")
    print("Dependency provisioning complete; configure must still verify actual versions.", flush=True)


def macro_values(paths):
    values = {}
    for path in paths:
        if path.is_file():
            for key, val in re.findall(r"^\s*#\s*define\s+(CONFIG_[A-Z0-9_]+)\s+([01])\b",
                                       path.read_text(errors="replace"), re.M):
                values[key] = val == "1"
    return values


def audit(profile, paths):
    p = read("policy.json")
    values = macro_values(paths)
    if not values:
        raise RuntimeError("No FFmpeg compilation configuration evidence")
    rows = []
    for feature in features(profile, p):
        macros = p["verification"].get(feature, ["CONFIG_" + feature.upper().replace("-", "_")])
        missing = [m for m in macros if not values.get(m)]
        status = "not-applicable" if feature in p["not_applicable_linux"] else "missing" if missing else "verified"
        rows.append({"feature": feature, "status": status, "required_macros": macros,
                     "missing_macros": missing if status == "missing" else []})
        print(f"{status:16} {feature}", flush=True)
    result = {"status": "FAIL" if any(r["status"] == "missing" for r in rows) else "PASS",
              "features": rows}
    return result


def package_runtime(ffdir):
    dest = OUT / "bundle"
    dest.mkdir(parents=True)
    shutil.copytree(ffdir / "bin", dest / "bin")
    lib = dest / "lib"
    lib.mkdir()
    # Capture transitive ELF dependencies. The host/kernel/glibc ABI still
    # applies; GPU drivers and dynamically loaded plugins are host-provided.
    executables = [ffdir / "bin/ffmpeg", ffdir / "bin/ffprobe"]
    copied = set()
    glibc = re.compile(r"^(?:linux-vdso|ld-linux|lib(?:c|m|dl|pthread|rt|resolv|util|anl)\.so)")
    for exe in executables:
        ldd = run("ldd", exe, capture=True)
        (OUT / "evidence" / (exe.name + "-ldd.txt")).write_text(ldd)
        if "not found" in ldd:
            raise RuntimeError("Unresolved linked libraries")
        for match in re.finditer(r"^\s*(\S+)\s+=>\s+(/\S+)\s+\(", ldd, re.M):
            soname, path = match.groups()
            if glibc.match(soname):
                continue
            if soname not in copied:
                shutil.copy2(Path(path).resolve(), lib / soname)
                copied.add(soname)
    for binary in ("ffmpeg", "ffprobe"):
        wrapper = dest / binary
        wrapper.write_text("#!/bin/sh\nset -eu\nD=$(CDPATH= cd -- \"$(dirname -- \"$0\")\" && pwd)\n"
                           "export LD_LIBRARY_PATH=\"$D/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}\"\n"
                           f'exec "$D/bin/{binary}" "$@"\n')
        wrapper.chmod(0o755)
        clean_env = os.environ.copy()
        clean_env.pop("LD_LIBRARY_PATH", None)
        subprocess.run([str(wrapper), "-version"], env=clean_env, check=True)
    (dest / "README.txt").write_text(
        "Run ./ffmpeg or ./ffprobe. Bundle is dynamically linked; requires a compatible "
        "Linux x86_64 glibc environment (Ubuntu 26.04 baseline). GPU drivers, Vulkan/OpenCL ICDs, "
        "fonts and plugin data are not embedded. No runtime GPU qualification was performed.\n")


def compile_ffmpeg(profile, jobs, debug, linkage):
    src = WORK / "ffmpeg"
    version = (WORK / "ffmpeg-version").read_text()
    p = read("policy.json")
    flags = ["--prefix=/opt/ffmpeg", "--enable-gpl", "--enable-version3",
             "--disable-doc", "--disable-autodetect", "--enable-libdrm"] + required_flags(profile)
    # Explicitly enable Nvidia header interface, required by CUDA/CUVID/NVDEC/NVENC.
    flags.append("--enable-ffnvcodec")
    if profile == "nonfree":
        flags.append("--enable-nonfree")
    if linkage == "shared":
        flags += ["--enable-shared", "--disable-static"]
    else:
        # static FFmpeg libraries, NOT falsely represented as fully static dependencies.
        flags += ["--enable-static", "--disable-shared"]
    flags += ["--enable-debug=3", "--disable-stripping"] if debug else ["--disable-debug"]
    flags += ["--extra-cflags=-I/usr/local/include", "--extra-ldflags=-L/usr/local/lib"]
    run(str(src / "configure"), *flags, cwd=src)
    evidence = OUT / "evidence"
    evidence.mkdir(parents=True, exist_ok=True)
    paths = [src / "config.h", src / "config_components.h"]
    # Fail fast on disabled features after configure, before compilation.
    report = audit(profile, paths)
    (evidence / "audit.json").write_text(json.dumps(report, indent=2) + "\n")
    if report["status"] != "PASS":
        raise RuntimeError("Strict configure audit failed")
    run("make", "-j", jobs, cwd=src)
    run("make", "install", cwd=src)
    run("ldconfig")
    os.environ["LD_LIBRARY_PATH"] = "/opt/ffmpeg/lib:/usr/local/lib"
    # Re-audit actual generated configuration after compilation.
    report = audit(profile, paths)
    if report["status"] != "PASS":
        raise RuntimeError("Strict compiled audit failed")
    (evidence / "audit.json").write_text(json.dumps(report, indent=2) + "\n")
    for path in paths:
        shutil.copy2(path, evidence / path.name)
    shutil.copy2(WORK / "dependency-report.json", evidence)
    shutil.copy2(CONFIG / "source-lock.json", evidence)
    shutil.copy2(CONFIG / "releases.json", evidence)
    (evidence / "configure-args.json").write_text(json.dumps(flags, indent=2) + "\n")
    (evidence / "apt-packages.txt").write_text(run("dpkg-query", "-W", "-f=${Package}\t${Version}\n", capture=True))
    ff = Path("/opt/ffmpeg")
    for kind in ("version", "buildconf", "encoders", "decoders", "filters", "hwaccels"):
        (evidence / (kind + ".txt")).write_text(run(ff / "bin/ffmpeg", "-" + kind, capture=True))
    run(ff / "bin/ffmpeg", "-hide_banner", "-v", "error", "-f", "lavfi", "-i",
        "testsrc2=size=64x64:rate=1", "-frames:v", "1", "-c:v", "libx264", "-f", "null", "-")
    package_runtime(ff)
    manifest = {"status": "PASS", "version": version, "profile": profile, "target": "linux/amd64",
                "linkage": linkage, "external_linkage": "dynamic", "debug": bool(debug),
                "gpu_runtime_tested": False, "libraries_verified": sum(r["status"] == "verified" for r in report["features"])}
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print("PASS: compile-time requirements and CPU smoke test", flush=True)


def main():
    ap = argparse.ArgumentParser()
    s = ap.add_subparsers(dest="cmd", required=True)
    p = s.add_parser("prepare")
    p.add_argument("version")
    p.add_argument("profile", choices=PROFILES)
    p = s.add_parser("deps")
    p.add_argument("profile", choices=PROFILES)
    p = s.add_parser("compile")
    p.add_argument("profile", choices=PROFILES)
    p.add_argument("jobs", type=int)
    p.add_argument("debug", type=int, choices=[0, 1])
    p.add_argument("linkage", choices=["shared", "static-libav"])
    a = ap.parse_args()
    try:
        if a.cmd == "prepare":
            prepare(a.version, a.profile)
        elif a.cmd == "deps":
            deps(a.profile)
        else:
            if not 1 <= a.jobs <= 128:
                raise ValueError("Invalid parallelism")
            compile_ffmpeg(a.profile, a.jobs, a.debug, a.linkage)
    except (ValueError, RuntimeError, OSError, subprocess.CalledProcessError) as exc:
        print("BUILD FAILED:", exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
