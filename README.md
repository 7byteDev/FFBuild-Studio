# FF BUILD STUDIO

**All-in-one, Docker-powered FFmpeg build orchestration for Linux and Windows targets.**

Developed by **Özgür Ulusoy · 7byte.dev** · [7byte.dev](https://7byte.dev/)  
**Release:** v0.1.0-alpha · **License:** MIT (orchestrator source)

> **Development preview:** The orchestration, language selection, build matrix, optional name, strict capability gates, evidence capture, manifests and integration-test fixtures are implemented. A real Docker/FFmpeg compilation against the latest BtbN checkout has not yet been completed. Full-library overlays must still be qualified on real targets; the tool deliberately refuses to certify a build with missing requirements.

FFBuild Studio wraps the [BtbN / FFmpeg-Builds project](https://github.com/FFmpeg-Builds/FFmpeg-Builds) rather than maintaining another complete cross-compilation toolchain. It offers a colorful terminal workflow and scriptable commands for streaming developers who need consistent, inspectable custom FFmpeg distributions.

## Highlights

- English (default), German and Turkish startup language choice.
- Linux and WSL2 host detection; installation of missing tools from supported distribution repositories.
- Docker Engine and Buildx validation. No automatic removal of Docker or modification of existing users/groups.
- Dynamically discover supported FFmpeg release branches **8.0 and newer**; optional development master.
- Build Linux, Windows, AMD64 or ARM64, individually or as a matrix.
- Essentials, Full, Full + NonFree, and optional LGPL profile.
- Static or shared outputs, optional debug symbols, and **optional custom build name**.
- Hardware support required in every profile where applicable: AMD AMF, NVIDIA CUDA/CUVID/NVDEC/NVENC, Intel oneVPL/QSV, VAAPI and Windows DirectX acceleration.
- Full profile adds the exact **47 requested libraries/features** to its baseline.
- Pre-build recipe discovery, post-build verification against actual FFmpeg configuration files, per-target logs, SHA-256 checksums and machine-readable manifests.
- BtbN recipe/patch overlay API for custom dependencies, with pinned-source starter generation.
- Non-interactive CLI, local history, runtime binary inspection and opt-in GPU smoke tests.

## Quick start

Download or clone this repository after publishing it. Run from the repository root on a supported Linux host.

~~~bash
chmod +x install.sh ffbuild
./install.sh
~~~

Select the language first. The installer checks prerequisites, offers to install missing requirements and validates Docker access before opening the menu. To check without modifying the host:

~~~bash
./install.sh --check --lang en
~~~

For an existing functioning Docker environment:

~~~bash
./ffbuild
~~~

If Docker or Buildx is unavailable in the enabled repositories, the installer exits with instructions instead of claiming success. It never adds users to the Docker group, downloads unverified installer scripts, or removes existing software.

## CLI and build matrix

~~~bash
./ffbuild sync
./ffbuild versions

# Inspect a build plan; no Docker compile or network action
./ffbuild plan --version 8.1 --os multi --arch both --profile full

# Check whether upstream recipes declare the requested libraries
./ffbuild audit --version 8.1 --os linux --arch amd64 --profile full

# Actual strict build; success requires compiled capability evidence
./ffbuild build --version 8.1 --os linux --arch amd64 --profile full

# Optional custom name; omit --name to preserve original BtbN archive names
./ffbuild --yes build --version 8.1 --os linux --arch amd64 \
  --profile full --link static --name medusa-ffmpeg
~~~

Use **./ffbuild --help** for all options. The example branch is illustrative: use versions to see what the checked-out upstream supports.

| Target | AMD64 | ARM64 |
| --- | --- | --- |
| Linux | linux64 | linuxarm64 |
| Windows | win64 | winarm64 if present in the selected BtbN checkout |

The actual set of usable variants is validated against the upstream checkout. Multi OS and Both expand into a matrix; jobs are independent and each has its own evidence and status.

## Build profiles

| Profile | Requested baseline | Additional requirements | BtbN engine |
| --- | --- | --- | --- |
| Essentials | Common streaming libraries (including x264/x265) | Hardware policy | GPL |
| Full | Essentials | All 47 additional capabilities + hardware | GPL |
| Full + NonFree | Full | FDK-AAC + hardware | NonFree |
| LGPL | Common baseline without x264/x265 | Hardware policy | LGPL |

**Essentials is a minimum capability profile in this alpha**, not yet a strictly size-minimized custom variant; upstream may compile additional GPL libraries. The Full profile is more stringent than the stock BtbN GPL profile. Every required library must be detected after the build. If upstream does not supply a recipe, a reviewed overlay is required. A newer FFmpeg release may expose integrations not available in an older one; unsupported combinations are never silently described as Full.

See [Capability policy](docs/CAPABILITIES.md) for the complete library list and platform exception rules, and [Hardware](docs/GPU.md) for Intel, AMD and NVIDIA runtime workflow.

## Optional custom name

In the interactive wizard, leave the **Custom build name** prompt empty for the standard BtbN filenames. For CI, simply omit **--name**.

| Input | Result example |
| --- | --- |
| No name | ffmpeg-n8.1-…-linux64-gpl-8.1.tar.xz (exact upstream name retained) |
| --name medusa-ffmpeg | medusa-ffmpeg-n8.1-…-linux64-gpl-8.1.tar.xz |

Custom names are limited to safe characters (letters, digits, dot, underscore, hyphen, maximum 64). The original binary names (ffmpeg, ffprobe, ffmpeg.exe) and the upstream FFmpeg version string are unchanged. The manifest records the optional custom name explicitly.

## Strict verification and outputs

A completed compiler process alone is not success. FFBuild Studio captures actual **config.h, config_components.h, config.mak** and the FFmpeg source revision before upstream cleanup; then independently validates the requested policy. Hardware features additionally require relevant encoder/decoder configuration macros.

- **PASS**: all applicable compile-time requirements verified.
- **PASS_WITH_EXCEPTIONS**: explicit --allow-platform-exceptions and recorded platform limitations.
- **FAIL**: missing recipe, failed compilation, missing capability, unsupported adapter, or artifact failure.
- **PRECHECK_ONLY**: recipe scan has not established compiled availability.

A failed compiled audit places existing archives in quarantine instead of publishing them to artifacts. Physical GPU runtime is separate and is never marked tested by a compile-time audit.

Default workspace: **~/.local/share/ffbuild-studio/** (or XDG data directory). Use --workspace PATH to change it.

~~~text
builds/<name-or-ffmpeg>-<UTC timestamp>-<id>/
  linux64-gpl/
    artifacts/                  # verified archives only
    evidence/
      recipe-audit.json
      compiled-audit.json
      config.h
      config_components.h
      config.mak
      config.log
      ffmpeg-commit.txt
    build.log
    manifest.json
    SHA256SUMS
    source/                     # disposable, retained upstream checkout
    quarantine/                 # only when compiled verification fails
~~~

## Documentation

- [Installation and supported hosts](docs/INSTALL.md)
- [How to use the wizard and CLI](docs/HOWTO.md)
- [Example terminal preview](docs/PREVIEW.md)
- [Capability policy and gap analysis](docs/CAPABILITIES.md)
- [Hardware acceleration and runtime tests](docs/GPU.md)
- [Extending BtbN with library overlays](docs/OVERLAYS.md)
- [Architecture and security decisions](docs/ARCHITECTURE.md)
- [Testing and release qualification](docs/TESTING.md)
- [Roadmap to a production-qualified Full build](docs/ROADMAP.md)
- [Deutsch: Schnellstart](docs/QUICKSTART.de.md) · [Türkçe: Hızlı başlangıç](docs/QUICKSTART.tr.md)
- [Publishing to GitHub](docs/REPOSITORY.md)
- [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md)

## Development

The primary CLI is Bash 4+ with a Python 3.8+ standard-library helper for structured policy, evidence, and manifests. No third-party language package is required.

~~~bash
make test
make lint
./ffbuild plan --version 8.1 --os multi --arch both
~~~

The automated tests use a mock BtbN Git checkout and fake Docker executable. No real FFmpeg binary is produced by those tests.

## Acknowledgements

FFBuild Studio is an independent orchestration project inspired by BtbN's excellent [FFmpeg-Builds](https://github.com/FFmpeg-Builds/FFmpeg-Builds). It uses upstream source at runtime and does not vendor BtbN, FFmpeg, or third-party codec source in this repository. FFmpeg and its dependencies retain their own licenses and trademarks. The MIT license here applies to this orchestration code only.

Developer: **Özgür Ulusoy** · [7byte.dev](https://7byte.dev/) · [@7byteDev](https://github.com/7byteDev)
