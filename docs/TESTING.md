# Testing and release qualification

~~~bash
make lint
make test
~~~

Tests use Python unittest and shell invocations. A fake Docker CLI verifies orchestration, not multimedia production. Its fixture archives are not FFmpeg binaries and never leave the test temporary directory.

Covered:
- Exact 47-library and ten hardware policy in all profiles.
- Dynamic version discovery filtering old branches; platform matrix.
- DirectX non-applicability, explicitly permitted ARM exceptions.
- Rejection of arbitrary missing mandatory libraries and missing hardware encoders.
- Fail-closed evidence capture, overlay replacement and pinned-source recipe requirements.
- Optional/default archive name behavior and path-traversal rejection.
- Simulated build success, compiled failure quarantine, manifest/checksum creation.

## Real production qualification

| Phase | Required evidence |
| --- | --- |
| Bootstrap | Installation in disposable VMs for documented host distributions/WSL2 |
| Source adapter | Pin BtbN commit; review generated build layout and capture |
| Baseline | Real Linux/Windows AMD64 static/shared Essentials builds |
| Full | Qualify missing recipes against all 47 additions; produce PASS manifests |
| NonFree | Qualify additional FDK-AAC |
| ARM64 | Linux/Windows ARM64 target-machine tests and recorded limitations |
| GPU | Physical Intel UHD/Iris Xe/Arc, AMD and NVIDIA test machines |
| Security | Review source pins, Docker provenance, overlays and CI permissions |
| Distribution | Verify archives, source correspondence, checksums and runtime dependencies |

The supplied alpha includes no validated FFmpeg binary. No end-to-end Docker job was run in its creation environment: Docker was unavailable and the upstream Git clone failed due to the environment's certificate chain. Do not treat mocked integration tests as evidence that every target compiles.
