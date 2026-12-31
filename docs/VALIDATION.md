# Validation status

## Executed

- Official FFmpeg 9.1/9.0.3/8.1.4/8.0.4 archives downloaded and SHA-256 measured. Each real configure script checked for profile flags.
- Ubuntu 26.04 package indices (main, universe, multiverse, restricted) downloaded to check Linux AMD64 package availability.
- Locked upstream source archives downloaded. Source SHA-256 and release commits recorded; Docker re-downloads or reuses verified cached archives.
- Go unit tests: plan validation, archive creation, Docker arguments, wizard navigation, three profiles, responsive menu.
- Python engine tests: 47 requested additions, 10 hardware requirements, 20 previously missing integrations, strict missing-macro failure and release locks.

- Actual Go terminal wizard was driven in a PTY (language, version, OS/arch, profile, custom name, debug default, build plan).
- The libquirc recipe was compiled locally from the pinned official source using cc, linked into a tiny client and executed successfully. Other recipes are not yet locally qualified.
- Final archive verification checks independently that exported audit entries match every required feature, not merely a PASS label.

## Not yet qualified

- Docker daemon/Buildx is unavailable in the development environment. No complete Docker compilation of FFmpeg or all upstream recipes was executed here.
- Source recipes were authored from actual upstream archives and documentation. Compiler/linking/compatibility errors may still need repair.
- GPU runtime, older glibc compatibility, Windows/ARM64 targets, fully static linkage and reproducible base/package snapshots are not qualified.
- Source hash pins do not verify upstream PGP signatures.

No fake PASS or successful archive is created by a failing build. A manual CI workflow supports real Docker qualification.
