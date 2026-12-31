# How to build

## Interactive flow

1. Launch ./install.sh or ./ffbuild.
2. Select English (default), Deutsch, Türkçe.
3. System detection; installation if needed; verify Docker daemon and Buildx.
4. Select **Create a new FFmpeg build**.
5. Synchronize BtbN when needed. The wizard discovers release addins from that checkout.
6. Choose FFmpeg branch (8.0 and newer), target operating system, architecture, profile and Static/Shared.
7. Optional custom name. Press Enter to use the exact original BtbN artifact names.
8. Choose whether to preserve debug symbols. ARM64 users may explicitly acknowledge documented limitations.
9. Review the plan, confirm, compile and verify.
10. Inspect the build logs, artifacts, SHA-256 file and JSON manifest.

Technical upstream logs and machine-readable report keys remain English in all locales. The principal menu, prompts and local status messages are localized.

## Batch build

Global options go before the command; build options go after it.

~~~bash
./ffbuild --lang en --workspace "$HOME/ffbuild-work" --yes \
  build --version 8.1 --os multi --arch amd64 --profile essentials --link static
~~~

Use the actual version from ./ffbuild versions. master means a rolling development branch. The upstream BtbN checkout is recorded by commit. FFmpeg's resolved commit is captured after compilation; moving branches and dependency downloads are not guaranteed bit-reproducible.

### Strict Full build

~~~bash
./ffbuild audit --version 8.1 --profile full
./ffbuild --yes build --version 8.1 --profile full --overlay ./overlays
~~~

If the recipe audit lists missing dependencies, inspect upstream and add pinned, reviewed recipes. Do not simply pass extra configure flags when the library binary, headers and linker metadata are absent. --try-unverified-recipes permits a build attempt when static recipe scanning is uncertain. It **does not bypass post-build verification**.

### Shared outputs

~~~bash
./ffbuild plan --version 8.1 --os windows --arch amd64 --profile full --link shared
~~~

### Custom names

~~~bash
# Default: unchanged BtbN archive name.
./ffbuild --yes build --version 8.1 --profile essentials

# Optional user-defined archive prefix and session name.
./ffbuild --yes build --version 8.1 --profile essentials --name medusa-ffmpeg
~~~

No binary is renamed. A custom name is not an FFmpeg source version/patch; it is an artifact label.

### Retry and cache

./ffbuild history lists completed/failed manifests. ./ffbuild cache reports workspace size and Docker cache. BtbN's own Docker caching remains in control. Retry a failed job by creating a new isolated job directory; checkpoint/resume of partially compiled dependencies is not implemented. Global cache pruning is not provided.

### Verify an artifact

After extracting a trusted binary built for the local host:

~~~bash
./ffbuild inspect ./ffmpeg > ffmpeg-inventory.txt
# Linux:
cd /path/to/build/linux64-gpl && sha256sum -c SHA256SUMS
~~~

See [GPU.md](GPU.md) for physical smoke tests. A Windows or ARM64 artifact should be inspected on a compatible target machine (or separately configured runtime), not automatically invoked on an incompatible host.

## Failure handling

- Read build.log and evidence/recipe-audit.json.
- A missing or disabled recipe blocks Full by default.
- Unsupported upstream layout blocks the evidence adapter rather than skipping evidence.
- A compiled failure records FAIL and quarantines any archive.
- Release only a suitable manifest whose status and actual target test results you have reviewed.
