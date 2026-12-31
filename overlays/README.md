# BtbN overlay

This directory is deliberately inactive by default. It is a **trusted local code extension point**, not a collection of certified third-party integrations. The strict Full profile currently exposes every missing recipe/build capability and fails closed.

Use `tools/recipe_init.py` to generate review-required starter recipes, or write BtbN-specific recipes under `scripts.d/`. Pinned source references, target guards, stage dependencies, static libraries, and pkg-config metadata are essential.

```bash
./ffbuild audit --version 8.1 --profile full --overlay ./overlays
./ffbuild --yes build --version 8.1 --profile full --overlay ./overlays
```

Replacements of upstream files require `--allow-overlay-replace`. Overlays execute inside the upstream build process; only enable sources you have reviewed. See [overlay authoring](../docs/OVERLAYS.md).
