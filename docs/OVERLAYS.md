# Integrating missing libraries in BtbN

FFBuild Studio maintains the strict Full policy independently of upstream. It does not pretend that passing --enable-foo installs foo.

The primary missing-work package is qualification of the historical 22 gaps in CAPABILITIES.md across desired targets and FFmpeg versions. Start by rerunning the actual recipe audit: some may now exist upstream.

## Inspect upstream

~~~bash
./ffbuild sync
./ffbuild audit --version 8.1 --profile full
~~~

The audit outputs per-target JSON and source recipe paths. An existing upstream script may have version/target guards; review ffbuild_enabled, ffbuild_configure and ffbuild_unconfigure. Never interpret recipe presence as a build result.

## Create a pinned starter recipe

BtbN integrates libraries under scripts.d and uses standardized build functions. The generator supports CMake and Autotools starter recipes; it intentionally requires a full 40-hex Git SHA. Supply your reviewed source revision, not HEAD/master.

~~~bash
# Replace REVIEWED_COMMIT with the actual verified 40-hex revision.
python3 tools/recipe_init.py --feature lcms2 \
  --repo https://github.com/mm2/Little-CMS.git \
  --commit REVIEWED_COMMIT --system autotools --overlay ./overlays
~~~

The placeholder is rejected by design. Choose a verified source revision from official upstream. A generic build system starter is not certified. Check target flags, dependencies, static linking, pkg-config metadata, version guards and source directory conventions. For Autotools verify bootstrap files/tools are available in the image.

[config/recipe-candidates.json](../config/recipe-candidates.json) contains source references for selected missing libraries to simplify initial work. It is neither a complete dependency solver nor a list of validated pins. Do not blindly activate candidates.

## Local overlay layout

~~~text
overlays/
  scripts.d/50-studio-lcms2.sh
  patches/<library>/*.patch
  addins/<optional>.sh
  variants/<optional>.sh
~~~

Only explicit --overlay is applied to a disposable checkout. Existing recipes are protected from accidental replacement; use --allow-overlay-replace only after reviewing a deliberate replacement. The tool rejects symlinks/path escapes, runs bash -n on scripts, and records an overlay content hash. This is not a security sandbox: scripts execute code during the BtbN build.

## Qualification checklist

1. Identify the first FFmpeg release with the required integration/macro.
2. Choose official source and immutable revision; save source metadata.
3. Implement correct build system and dependencies. Cross-compilation may require host-generated tools, architecture-specific patches or extra static linkage.
4. Test Docker dependency layer for every supportable OS/architecture.
5. Check FFmpeg configure and actual encoder/filter/decoder registration.
6. Run post-build policy verification.
7. Run target-machine tests and document exceptions.
8. Add an automated qualification fixture/test where possible.

Libraries without working BtbN recipes remain a failure in strict Full by default. For an unavailable FFmpeg API in an older release, qualify a newer release or review source patches; do not fabricate a feature.

BtbN recipe references: https://github.com/FFmpeg-Builds/FFmpeg-Builds ; https://github.com/BtbN/FFmpeg-Builds/blob/master/scripts.d/50-onevpl.sh .
