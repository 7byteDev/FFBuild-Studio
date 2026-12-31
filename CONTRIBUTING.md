# Contributing

Read [Architecture](docs/ARCHITECTURE.md), [Capability policy](docs/CAPABILITIES.md) and [Testing](docs/TESTING.md).

1. Create a topic branch and describe the target/feature.
2. Keep shell commands argument-safe and preserve fail-closed audit.
3. Pin new dependency sources. Explain license, target guards, static dependencies and runtime requirements.
4. Run make lint test. For dependency changes, supply actual Docker compile configuration and specific target-machine verification.
5. Include evidence of before/after behavior, not just a configure flag.
6. Update English, German and Turkish local menu translations.
7. Never include FFmpeg binaries, Docker layers, secrets, private paths or private logs in PRs.

Use GitHub Issues after the repository is published. Report OS, architecture, BtbN/FFmpeg commit, profile and redacted audit excerpts.
