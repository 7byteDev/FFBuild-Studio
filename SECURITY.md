# Security policy

This is a development preview. Only the latest published source revision will be supported initially.

Report private vulnerabilities through the repository's GitHub Security Advisories after publication, or developer contact information at https://7byte.dev/. Do not post secrets, tokens, proprietary source or sensitive logs publicly.

FFBuild Studio invokes Docker and upstream build scripts. Treat Docker access as privileged and run on a trusted dedicated build host. Review custom overlays before executing. Use secure TLS, verified pins and a least-privilege environment. No automatic GPU driver installation, group membership changes, Docker removal or TLS bypass.
