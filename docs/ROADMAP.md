# Roadmap

## v0.1.0-alpha — implemented

- [x] Multilingual CLI and bootstrap
- [x] Dynamic branches >= 8.0
- [x] OS/architecture/linkage matrix
- [x] Optional archive label; original names by default
- [x] BtbN job adapter, offline plan and source audit
- [x] Exact 47 extra Full capabilities and ten GPU components
- [x] Compiled evidence, mandatory verification, quarantine
- [x] Basic runtime inventory and opt-in GPU test
- [x] Per-target logs, manifests, SHA-256, history
- [x] Overlay API and pinned-source starter recipe generator
- [x] Mocked tests and CI
- [ ] Real Docker job qualification

## v0.2 — library qualification sprint

For each historical gap run a current BtbN recipe scan, determine compatible FFmpeg releases, implement missing/disabled recipe or source patch, compile per target and add evidence. Reuse supported existing recipes where possible.

- [ ] ladspa
- [ ] lcms2
- [ ] libastcenc
- [ ] libbs2b
- [ ] libcaca
- [ ] libcdio
- [ ] libcodec2
- [ ] libflite
- [ ] libilbc
- [ ] liblc3
- [ ] liblensfun
- [ ] libmodplug
- [ ] libmysofa
- [ ] libopencolorio
- [ ] libqrencode
- [ ] libquirc
- [ ] librabbitmq
- [ ] libshine
- [ ] libsvtjpegxs
- [ ] libxevd
- [ ] libxeve
- [ ] whisper on each supported version/target
- [ ] Refresh the 25 previously observed features and qualify baseline libraries.
- [ ] Qualify hardware registry on real target GPUs and document platform exceptions.

The list is a historical gap backlog, not a claim all 22 are missing from current upstream. Milestone complete only with compiled audit and target runtime evidence. No fake PASS.

## v0.3 — production operations

- [ ] Version-pinned dependency lock and base image digests, source SBOM/attestations
- [ ] Reduced-size Essentials variant instead of current minimum-feature baseline
- [ ] Job scheduling, safe reusable download cache, resume of proven stages
- [ ] GPU qualification for AV1, decoding and filter pipelines
- [ ] Signed release archives, reproducible build investigation
- [ ] Optional richer Go/Bubble Tea TUI; keep Bash CLI and noninteractive mode
