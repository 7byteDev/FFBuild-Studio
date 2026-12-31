# FFBuild Studio

**Independent FFmpeg build orchestration for Docker — 7byte.dev**

FFBuild Studio compiles FFmpeg from official upstream sources in an isolated Docker environment. Its interactive terminal application is written in **Go**, using **Bubble Tea**, **Lip Gloss** and **Bubbles**. It does not use BtbN scripts or precompiled FFmpeg releases.

Developer: **Özgür Ulusoy** · [7byte.dev](https://7byte.dev/) · [GitHub organization](https://github.com/7byteDev)

> **v0.2.0-alpha — Linux AMD64 qualification release.** The Go interface, build engine, source recipes and strict verification are implemented. A complete Docker build of all dependencies has not yet been executed in development. Do not deploy an unverified build as a production release.

## Quick start

Extract the release ZIP, then run:

```bash
cd FFBuild-Studio-Independent
chmod +x install.sh ffbuild
./install.sh
```

The release contains compiled Go host executables for Linux AMD64 and ARM64. The first language selector is the actual Go TUI, even without Go installed. A Git source-only checkout installs/uses Go >= 1.22 and builds the interface.

The installer detects the Linux distribution and architecture, offers English (default), German and Turkish, checks and installs Docker/Buildx as needed, and verifies Docker access. Existing Docker installations and group memberships are preserved.

```bash
./ffbuild
./ffbuild --lang de
./ffbuild doctor
./ffbuild versions
```

## Main menu

- **New FFmpeg Build** — version, OS, architecture, profile, linkage, custom name, debug symbols and confirmation.
- **System Check & Repair** — actual host and Docker checks.
- **Build Presets** — Essentials, Full or Full + NonFree.
- **Build History & Artifacts** — review saved sessions.
- **Cache & Workspace** — inspect storage and Docker cache without automatic deletion.
- **Library Sources** — recipe catalog and source lock.
- **Change language / Exit**

Use arrow keys, Enter, Esc or numeric shortcuts. A Linux host is required; Windows hosts can use a properly configured WSL2 environment.

## Build profiles

| Profile | Mandatory requirements |
| --- | --- |
| Essentials | 19 baseline streaming-related libraries + applicable GPU support |
| Full | Essentials + all 47 requested features (duplicates deduplicated) + applicable GPU support |
| Full + NonFree | Full + FDK-AAC, FDK xHE-AAC, Fraunhofer MPEG-H decoder + applicable GPU support |

The 47-feature list and 10 hardware APIs are in [config/policy.json](config/policy.json). A missing required feature fails the build. DeckLink requires a separately provided proprietary Blackmagic SDK and is not included in this alpha. CUDA NVCC/SDK filters are not included; CUDA driver API, NVENC, NVDEC and CUVID are required. NonFree is not a claim that all proprietary SDKs are bundled.

### Target support

| Target | v0.2.0-alpha |
| --- | --- |
| Linux AMD64 | Implemented; end-to-end qualification pending |
| Linux ARM64 | Planned, disabled in TUI |
| Windows AMD64 | Planned, disabled in TUI |
| Windows ARM64 | Planned, disabled in TUI |
| Multi OS | Planned |

ARM64 **host** binaries run the Go application, but an AMD64-capable Docker builder is required for the current build target. Emulation is not installed automatically.

### FFmpeg versions

Official archives for 9.1, 9.0.3, 8.1.4 and 8.0.4 were downloaded and SHA-256 locked. All four have the Essentials configure flags. The exact Full and NonFree profiles require 9.1 in this release; older versions lack required flags (including ASTC). The application rejects them before Docker. Flag availability is not proof of compilation. The source lock validates integrity against the downloaded archive; upstream PGP signatures have not been independently verified.

## CLI automation

```bash
./ffbuild plan --version 9.1 --profile nonfree --name kastix-ffmpeg
./ffbuild build --version 9.1 --profile nonfree --name kastix-ffmpeg --yes
./ffbuild build --version 8.1.4 --profile essentials --yes
./ffbuild build --version 9.1 --profile full --linkage static-libav --jobs 4 --yes
./ffbuild --workspace /srv/ffmpeg-builds build --version 9.1 --profile full --yes
```

Shared is the default. Static libav links FFmpeg's own libraries statically; external libraries remain dynamic. Fully static executables are not qualified or advertised.

**Optional custom build name (press Enter for default name)** — a blank value uses a standard independent filename (e.g. ffmpeg-9.1-linux-amd64-full-shared.tar.gz). Enter kastix-ffmpeg to produce kastix-ffmpeg.tar.gz. Each session has its own unique directory.

## Build pipeline

1. Go validates the plan and creates a session.
2. Docker Buildx provisions the Ubuntu 26.04 build environment.
3. Download official FFmpeg source; verify SHA-256.
4. Resolve each required dependency through signed APT repositories or a locked upstream source recipe. ASTC and AMF deliberately use newer source releases. BuildKit caches checksum-verified archives.
5. Run FFmpeg configure with the required flags; strictly inspect generated CONFIG macros.
6. Compile, install and audit again; run a CPU encoding smoke test and collect actual encoder/decoder/filter/hwaccel inventories.
7. Export the Linux bundle and evidence, then package an archive and its SHA-256 checksum only when all checks passed.

A failed build keeps its log and session status. No codec development libraries are installed on the host; no Docker socket or privileged container is used for compilation.

## Outputs

Default workspace: ~/.local/share/ffbuild-studio-independent/

```text
builds/
└── kastix-ffmpeg-2026...-123456/
    ├── build.log
    ├── session.json
    ├── kastix-ffmpeg.tar.gz
    ├── kastix-ffmpeg.tar.gz.sha256
    └── export/
        ├── manifest.json
        ├── bundle/
        │   ├── ffmpeg
        │   ├── ffprobe
        │   ├── bin/
        │   └── lib/
        └── evidence/
            ├── audit.json
            ├── config.h
            ├── config_components.h
            ├── configure-args.json
            ├── dependency-report.json
            ├── source-lock.json
            ├── apt-packages.txt
            ├── encoders.txt
            ├── decoders.txt
            ├── filters.txt
            └── hwaccels.txt
```

```bash
sha256sum -c kastix-ffmpeg.tar.gz.sha256
mkdir kastix-ffmpeg
tar -xzf kastix-ffmpeg.tar.gz -C kastix-ffmpeg
./kastix-ffmpeg/bundle/ffmpeg -version
./kastix-ffmpeg/bundle/ffmpeg -encoders
./kastix-ffmpeg/bundle/ffmpeg -hwaccels
```

Run the wrappers in bundle/ so the loader can find bundled shared libraries. The bundle is dynamically linked against the Ubuntu 26.04 build environment ABI; it does **not** promise compatibility with Ubuntu 24.04 or older glibc. Vendor drivers, Vulkan/OpenCL ICDs, fonts and plugins are system resources. Compiled GPU support does not prove runtime operation.

## Repository layout

```text
cmd/ffbuild/       Go CLI
internal/studio/   Go orchestrator, TUI, archive and history
config/            Release locks, source locks, profiles, recipes
engine/build.py    Container-only dependency/FFmpeg build engine
Dockerfile         Independent Linux toolchain/exporter
install.sh         Host prerequisite bootstrap
ffbuild            Launcher
docs/              Installation, how-to, sources, validation, roadmap
tests/             Dependency and strict audit tests
.github/workflows/ CI and manual Docker qualification
```

## Development

```bash
go mod download
make lint test
make build
./ffbuild
```

Go >= 1.22, Python >= 3.12, Bash. Docker is unnecessary for unit tests. Release executables are optional and built from the Go source; bin/ is ignored in Git. Upstream sources are SHA-256 pinned. The Docker base tag and APT versions are not snapshot/digest pinned yet; resolved package versions are recorded in output evidence.

## Documentation

- [Installation & troubleshooting](docs/INSTALL.md)
- [Build how-to](docs/HOWTO.md)
- [Hardware support](docs/HARDWARE.md)
- [Upstream source catalog](docs/SOURCES.md)
- [Validation and limitations](docs/VALIDATION.md)
- [Roadmap](docs/ROADMAP.md)

## License

Orchestration code is MIT licensed. FFmpeg and upstream libraries retain their own terms and patent obligations. The project does not redistribute their source archives. NonFree build artifacts are not published by the qualification workflow.

Copyright © 2026 Özgür Ulusoy / 7byte.dev.

## Real terminal preview

![Actual Go terminal rendering from the development host](docs/terminal-preview.png)

The screenshot is rendered from the actual Go application's View with real host checks. CHECK REQUIRED is correct on the development host, which does not have Docker.
