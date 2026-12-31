# Installation

Linux AMD64 and ARM64 hosts supported; an ARM64 host needs an AMD64-capable Docker builder for this alpha. Recognized package managers: apt, dnf, pacman, zypper. Docker must be reachable. WSL2 and rootless Docker can be used if already configured.

Recommended build host: 8 CPU threads, 16 GiB RAM, 50 GiB disk space (actual demand varies). For smaller hosts use --jobs 2.

```bash
./install.sh
./install.sh --lang en --yes --no-launch
./install.sh --check
(cd bin && sha256sum -c SHA256SUMS)
```

The ZIP includes compiled TUI applications; a source-only clone compiles the UI using Go >=1.22. If a distro's Go version is older, install a supported compiler from https://go.dev/dl/.

Docker group membership is privileged and is not modified automatically. Configure rootless Docker or administrator-approved access. Do not chmod the Docker socket world-writable. Root builds and logs live in root's workspace.

## Troubleshooting

```bash
./ffbuild doctor
docker info
docker buildx version
docker buildx inspect
```

- Buildx missing: install the distro plugin or official Docker Buildx plugin.
- Docker access denied: configure daemon and access; rerun installer.
- Version/profile incompatible: select 9.1 for exact Full/NonFree.
- SHA-256 mismatch: do not bypass verification; review the upstream release and update the lock properly.
- Build failed: inspect session build.log; local artifacts are exported only when the whole stage succeeds.
- Insufficient memory: lower --jobs. Completed Docker layers and source archive cache can be reused.
- Library/runtime error: the generated bundle requires a compatible Ubuntu 26.04-era Linux ABI.
- GPU encoder fails: check matching vendor driver, device access, GPU generation and runtime.

Registry/source connectivity is labeled NOT TESTED until the real build requests it. The installer never deletes Docker images, volumes, containers or caches.
