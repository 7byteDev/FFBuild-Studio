# Roadmap

## Alpha

Independent Go TUI and Docker build engine, Linux AMD64, three profiles, locked releases and source recipes, strict compile-time audit, session history, checksums.

## Next qualification blockers

1. Complete real Essentials 9.1 build in clean Linux AMD64 Docker.
2. Complete Full and correct recipe/compiler issues.
3. Complete Full + NonFree, FDK 3.0 and MPEG-H.
4. Run physical NVIDIA, AMD, Intel GPU tests.
5. Test deployment ABI and explore older glibc compatible toolchains.
6. Pin Docker base digest and distribution package snapshots; verify upstream signatures.
7. Collect license notices/SBOM for redistributable artifacts.
8. Qualify fully static linkage across every dependency.
9. Add Linux ARM64 with explicit capability/architecture compatibility.
10. Implement independent Windows AMD64/ARM64 cross-toolchains and D3D/DXVA.
11. Add multi-target builds, optional vendor SDK inputs, reviewed release updates and release CI.

Only mark a target/profile qualified after actual compilation, audit and documented runtime checks.
