# Security

No privileged build containers or Docker socket mounts. HTTPS archives are verified against explicit SHA-256 pins; signed APT repositories supply distro packages. The installer does not remove existing Docker installations or automatically modify Docker access groups. Supply-chain and ABI hardening remain qualification tasks. Report vulnerabilities privately via https://7byte.dev/. Do not include registry credentials, secrets or tokens in reports.
