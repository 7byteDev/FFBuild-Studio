# Repository Guidelines

## Project Structure & Module Organization

FFBuild Studio orchestrates BtbN FFmpeg builds for Linux and Windows targets. `ffbuild` is the CLI and interactive wizard; `install.sh` handles bootstrap. `lib/` contains Bash orchestration, platform checks, UI, and translations. `tools/` contains Python policy audits, evidence capture, overlays, manifests, and GPU probes. Policy data lives in `config/`; custom dependency guidance lives in `overlays/`. Tests are in `tests/`, usage examples in `examples/`, and architecture and qualification documentation in `docs/`.

## Build, Test, and Development Commands

Run from the repository root on Linux or WSL2 with Bash, Python 3, and Make:

- `make lint`: check shell syntax, compile Python sources, and validate policy JSON.
- `make test`: run `python3 -m unittest discover -s tests -v`.
- `make plan`: preview the example multi-platform build matrix.
- `make doctor`: inspect host prerequisites.
- `./ffbuild`: launch the interactive workflow.
- `./ffbuild sync`: fetch the managed upstream checkout.
- `./ffbuild build --version 8.1 --os linux --arch amd64 --profile full`: compile through Docker. Use `./ffbuild versions` to select an available version.

Real builds require Docker Engine and Buildx; planning does not compile FFmpeg.

## Coding Style & Naming Conventions

Use four-space indentation in Python and Bash blocks, following neighboring code. Use `snake_case` for functions and Python modules, uppercase shell configuration variables, and `test_*.py` for test modules. Quote shell expansions and preserve argument-safe command execution. Update English, German, and Turkish menu translations in `lib/i18n.sh` together. `make lint` provides syntax checks; no automatic formatter is configured.

## Testing Guidelines

Tests use Python `unittest`, temporary directories, and a fake Docker CLI. Add `test_*` methods for changed behavior, especially missing capabilities, invalid inputs, and evidence failures. No numeric coverage threshold is documented. Run `make lint test` before submitting. Mock results establish orchestration behavior; dependency changes also require real Docker compilation evidence and target-machine verification per `docs/TESTING.md`.

## Commit & Pull Request Guidelines

This distribution has no Git history available to establish commit conventions. Use concise, imperative commit subjects and focused topic branches. PRs should explain the target or feature, link relevant issues when available, and include before/after evidence and validation results. Pin dependency sources and document licensing, target guards, static dependencies, and runtime requirements.

## Security & Agent Instructions

Preserve fail-closed audits. Never commit binaries, Docker layers, secrets, private paths, or private logs. Use the installed `codebase-memory` skill for structural codebase exploration; verify source directly when index coverage is unavailable.
