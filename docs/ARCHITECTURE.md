# Architecture

~~~mermaid
flowchart LR
    U[Language + wizard / CLI] --> D[Host prerequisites]
    D --> S[Managed BtbN source]
    S --> M[Build matrix]
    M --> J[Isolated job checkout]
    J --> O[Explicit reviewed overlays]
    O --> A[Recipe pre-audit]
    A --> B[BtbN Docker makeimage + build]
    B --> C[Capture compiled configuration]
    C --> V{Strict policy}
    V -->|PASS| P[Artifacts + manifest + checksums]
    V -->|FAIL| Q[Failure report / quarantine]
~~~

## Design decisions

- Bash orchestration is the portable entrypoint. Python standard library owns structured policy, evidence and manifests.
- BtbN source is not modified in-place. A job clones its recorded Git commit; only a disposable copy receives the optional overlays and evidence adapter.
- Release versions discovered from addins; target support checked against actual variants files.
- Optional artifact name validated and applied only to output archive prefixes. Original binary names and version metadata are unchanged.
- Conservative recipe scanning is separate from verification against actual compiled macros.
- The evidence adapter inserts a guarded capture following upstream's Docker compilation anchor, before cleanup. It fails closed upon an unrecognized shell layout.
- Normal archive packaging is performed by BtbN. The runner records results and SHA-256 sums.
- Workspace lock guards one operation per workspace. SIGKILL can leave a stale lock. Check no build is active before manually removing it. BtbN uses Docker builder/image names that may be shared; don't run independent BtbN processes concurrently on the same daemon without isolation.
- No global Docker prune, group membership changes, driver installation, package removal or automated publication.
- Remote sources and overlay code are trusted execution inputs. Use reviewed pins, TLS, dedicated Docker host, least privilege and explicit overlay review.
- Moving FFmpeg source branches are not bit-reproducible solely by recording the BtbN commit. Resolved FFmpeg commit and overlay hash are captured. Locking every dependency and base image digest is future work.

| Module | Responsibility |
| --- | --- |
| ffbuild | Command frontend, wizard and argument parser |
| install.sh | Bootstrap with language selection |
| lib/ui.sh, lib/i18n.sh | ANSI styles, selection and translations |
| lib/platform.sh | Host detection and package installation |
| lib/core.sh | Planning, source sync, job execution and output |
| tools/capabilities.py | Strict policy and audits |
| tools/capture.py | Upstream evidence adapter |
| tools/overlay.py | Controlled overlay staging |
| tools/manifest.py | SHA-256 and JSON manifests |
| tools/recipe_init.py | Pinned-source starter recipe generation |
| tools/gpu_probe.py | Opt-in physical GPU encoder tests |
