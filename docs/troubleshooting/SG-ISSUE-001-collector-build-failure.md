# SG-ISSUE-001 — Wazuh Collector Build Failure

## Issue Information

- Issue ID: SG-ISSUE-001
- Date: December 3, 2026
- Component: Wazuh network log collector
- Environment: Ubuntu 24.04 LTS Docker image
- Status: Resolved

## Problem

The initial Wazuh collector Docker image build failed
during installation of the Wazuh Agent package.

The minimal Ubuntu image did not contain the adduser
utility required during package installation.

## Root Cause

The collector image was intentionally designed with a
minimal set of installed packages.

The initial dependency list did not explicitly include
adduser, which was required by the Wazuh Agent
installation process.

This caused the package installation stage to fail.

## Resolution

The adduser package was explicitly added to the
collector Dockerfile dependency list.

Updated dependencies:

- curl
- ca-certificates
- procps
- lsb-release
- adduser

The collector image was rebuilt successfully.

## Validation

The following checks passed after the correction:

- Docker image build.
- Wazuh Agent package installation.
- Agent version verification.
- Startup script syntax validation.
- Native Wazuh configuration validation.
- Read-only Suricata log access.
- Agent enrollment and manager connectivity.
- Live Suricata event forwarding.
- Wazuh Dashboard alert visualization.

## Security Considerations

The resolution did not require disabling package
verification or weakening container security controls.

The downloaded Wazuh Agent package continued to be
verified using its expected SHA-256 checksum.

## Lessons Learned

- Minimal container images may omit utilities expected
  by package installation scripts.
- Application dependencies and installation dependencies
  must both be considered.
- Successful image creation alone does not establish
  correct application behavior.
- Configuration and runtime integration must be
  independently validated.

## Preventive Measures

- Explicitly declare required installation dependencies.
- Review package installation errors before modifying
  container privileges or security settings.
- Validate newly built images before deployment.
- Document dependency-related build failures.

## Final Status

Resolved.

The corrected collector successfully forwards Suricata
network detection events to the Wazuh Manager.

Integration evidence is documented in
[SG-TEST-005](../../tests/SG-TEST-005-suricata-network-detection.md).
