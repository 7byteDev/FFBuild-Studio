# Installation

## Host requirements

- Linux host, or an explicitly configured Linux distribution under WSL2. Running natively on Windows/macOS is not supported by this Bash bootstrap; Windows is a build target.
- Bash 4+ (5+ recommended), Git, Python 3.8+, Docker Engine/CLI and Docker Buildx.
- A Docker daemon accessible by the current account; the tool also supports a correctly configured rootless daemon where upstream supports it.
- HTTPS access to BtbN and FFmpeg Git repositories, dependency sources and Docker registries.
- Sufficient free space, RAM, CPU and time. Full cross-toolchains and Docker layers can be large. Start with 50–100 GB available and 8–16 GB RAM as a planning recommendation, not a guaranteed minimum; multi-target builds may need more.

| Host | Package manager | Bootstrap approach |
| --- | --- | --- |
| Ubuntu / Debian and selected derivatives | APT | Distribution docker.io, available Buildx package, Git and Python |
| Fedora / selected RHEL-family distributions | DNF | Available Moby/Docker packages and Buildx |
| Arch / Manjaro | Pacman | Distribution Docker and Buildx |
| openSUSE / SLES | Zypper | Available Docker and Buildx packages |

Distribution and repository combinations are not all qualified. Package names vary with release and enabled repositories. The bootstrap does not install random third-party repos or run downloaded shell scripts. For Docker official instructions use https://docs.docker.com/engine/install/ and https://docs.docker.com/build/buildx/ .

## Interactive installation

~~~bash
cd FFBuild-Studio
chmod +x ./install.sh ./ffbuild
./install.sh
~~~

Choose English (default), Deutsch, or Türkçe. Approve installing missing dependencies. The installer does not deliberately remove or replace an existing Docker installation. It may enable/start the system Docker service if the daemon cannot be reached and systemd is active.

## Unattended installation

~~~bash
./install.sh --lang en --yes --no-launch
./ffbuild --lang en doctor
~~~

--yes approves the host package/service installation prompts. --check is inspection-only.

## Docker access

~~~bash
docker version
docker info
docker buildx version
~~~

If Docker is installed but not available to the current user, follow [Linux post-install configuration](https://docs.docker.com/engine/install/linux-postinstall/) or rootless setup. Docker group membership gives powerful access; the bootstrap intentionally does not modify groups. On WSL2 configure the daemon or enable integration with existing Docker Desktop installation.

The installer requires the actual Docker Engine CLI, not an alias or incompatible substitute. It stops when verification fails.

## Workspace and upstream

~~~bash
./ffbuild --workspace "$HOME/ffbuild-work" sync
./ffbuild --workspace "$HOME/ffbuild-work" versions
~~~

The default managed source is under the workspace. Use --ref <branch-or-commit> before sync to select a known upstream revision. Managed source updates refuse local modifications.

An existing, trusted checkout can be used without changing it:

~~~bash
./ffbuild --upstream-dir "$HOME/src/FFmpeg-Builds" versions
./ffbuild --upstream-dir "$HOME/src/FFmpeg-Builds" plan --version 8.1
~~~

Do not disable TLS verification if repository access fails. Correct trusted CA configuration or proxy, then retry.

## Uninstall

There is no global package removal command by design. FFBuild Studio is run directly from its repository. Delete the repository when no longer needed; review and back up the configured workspace before manually deleting it. Already installed host prerequisites remain installed. Never blindly remove Docker volumes or global images.
