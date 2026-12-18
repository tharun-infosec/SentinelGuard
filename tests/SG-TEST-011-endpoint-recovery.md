# SG-TEST-011 — Endpoint Backup and Operational Recovery

## Objective

Validate recovery of the original monitored endpoint from
a protected filesystem backup while preserving its
existing Wazuh authentication identity.

## Test Environment

- Date: December 7, 2026
- Original endpoint image: sentinelguard-endpoint:1.3
- Recovery image: sentinelguard-endpoint-recovery:v13-private
- Recovery container: sentinelguard-rollback-validation
- Wazuh version: 4.14.10
- Network: sentinelguard-lab
- Memory limit: 512 MiB
- CPU limit: 1 CPU

## Backup Verification

The original endpoint filesystem and container inspection
metadata were exported to a protected local backup directory.

The filesystem archive was approximately 128 MiB.

All five protected recovery files passed SHA-256
checksum verification.

Backup files were owned by root with permissions 0600
and excluded from version control.

## Isolated Filesystem Recovery

The exported filesystem was successfully imported
as a private Docker recovery image.

Initial filesystem validation encountered permission
restrictions because all Linux capabilities were dropped.

Adding supplementary Wazuh group membership (GID 103)
resolved the access restriction without restoring
Linux capabilities or modifying file permissions.

All seven essential filesystem checks passed.

The recovered authentication identity matched the
protected identity backup byte-for-byte.

## Operational Recovery

The recovered endpoint was started using the original
resource limits and startup command.

Both existing endpoint containers remained stopped
to prevent duplicate Wazuh authentication identities.

The recovered endpoint successfully initialized
Nginx, SSH, rsyslog and the Wazuh agent.

Existing Wazuh agent ID 002 transitioned from
Pending to Active.

No duplicate agent registration was observed.

Normal HTTP requests returned status 200.

Authentication log permissions were verified as
syslog:adm with mode 0640.

## Security Detection Verification

A controlled HTTP request was generated against:

    /sg-rollback-web-validation

Observed results:

- HTTP response: 404
- Source IP: 172.19.0.4
- Agent ID: 002
- Rule ID: 31101
- Rule level: 5
- Decoder: web-accesslog
- Alert ID: 1796662810.20790
- Alert timestamp: 2026-12-07T17:00:10.887+0000

The request was recorded in the recovered endpoint's
Nginx access log and successfully detected by Wazuh.

## Shutdown Verification

The recovered container was stopped within 30.38 seconds.

- Container exit code: 0
- OOMKilled: false
- SSH shutdown: successful
- Rsyslog shutdown: successful

The Wazuh syscheckd process required forced termination
during the shutdown procedure.

All endpoint containers were confirmed stopped.

## Security Considerations

The recovery archive and imported recovery image contain
sensitive authentication material.

Neither must be published or transferred to a public
container registry.

## Limitations

- Recovery was tested within the existing Wazuh environment.
- External backup verification remains pending.
- Complete infrastructure disaster recovery remains untested.
- Not every endpoint detection scenario was repeated.
- Container runtime metadata requires separate preservation.
- The original endpoint remains preserved.
- Unified Compose deployment remains pending.

## Follow-up Verification — December 8, 2026

The limitations listed above describe the original
recovery test state on December 7, 2026.

Subsequent verification completed the following:

- Encrypted the endpoint recovery archive using
  GPG symmetric AES-256 encryption.
- Transferred the encrypted archive and checksum
  manifest to the Windows host outside the Kali VM.
- Verified the encrypted archive SHA-256 checksum
  on both the Kali guest and Windows host.
- Removed the original v1.3 endpoint container
  after successful backup and recovery validation.
- Deployed the v1.5 endpoint, Suricata sensor and
  collector under the unified infrastructure
  Compose project.
- Successfully repeated integrated security
  detection and incident response validation.

Complete infrastructure disaster recovery and
fresh-install reproducibility remain unverified.

See [SG-TEST-012](SG-TEST-012-final-integration.md)
for the subsequent integration verification.

## Final Result

PASS — All nine defined recovery milestones completed.

Functional endpoint recovery, authentication identity
preservation and security alert delivery were demonstrated
through controlled laboratory testing.
