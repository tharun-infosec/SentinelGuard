# SG-ISSUE-008 — Endpoint Authentication Log Permission Failure

## Status

Resolved and regression tested.

## Date

2026-12-07

## Affected Component

- SentinelGuard Ubuntu endpoint
- Endpoint image version 1.4
- rsyslog authentication logging
- Wazuh agent 4.14.10

## Problem Description

During migration to a freshly created endpoint container, rsyslog encountered a permission-denied error while writing authentication events to `/var/log/auth.log`.

The Wazuh agent could connect to the manager, but reliable SSH authentication monitoring depended on successful local log generation.

## Root Cause

The endpoint startup script created the authentication log using `touch` while running as root.

The newly created file had root ownership and mode 0644.

The rsyslog daemon drops privileges to the syslog user and therefore could not write to the root-owned authentication log.

The existing endpoint had previously initialized log files, which masked this defect during earlier restart testing.

## Resolution

The endpoint startup script was updated to explicitly configure authentication log ownership and permissions before starting rsyslog.

```bash
touch /var/log/auth.log
chown syslog:adm /var/log/auth.log
chmod 0640 /var/log/auth.log
```

A new endpoint image was built using version 1.5.

## Security Considerations

- No additional Linux capabilities were granted.
- rsyslog privilege dropping was retained.
- Authentication logs were not made world-writable.
- Wazuh agent identity was preserved using a read-only bind mount.
- Agent credentials remain excluded from version control.

## Validation Results

| Test | Result |
|---|---|
| Fresh endpoint image build | PASS |
| Authentication log ownership | syslog:adm |
| Authentication log permissions | 0640 |
| Wazuh agent identity preservation | PASS |
| SSH invalid-user detection | PASS |
| File creation detection | PASS |
| File modification detection | PASS |
| File deletion detection | PASS |
| HTTP connectivity | PASS |
| HTTP 404 detection | PASS |
| Graceful container shutdown | PASS |
| Endpoint restart | PASS |
| Post-restart SSH detection | PASS |
| Suricata integration | PASS |

## Observed Evidence

- Wazuh agent ID: 002
- SSH detection rule: 5710
- Fresh endpoint SSH alert ID: 1796622406.7109
- Post-restart SSH alert ID: 1796623665.14467
- Post-restart SSH detection latency: approximately 0.810 seconds
- Graceful shutdown duration: 1.28 seconds
- Container exit code: 0
- OOM termination: false

## Lessons Learned

Successful service startup does not guarantee successful log generation.

Fresh container creation and existing container restart must be tested independently because persistent runtime state can conceal initialization defects.

File ownership and permissions should be explicitly established during container initialization rather than relying on previous runtime state.

## Remaining Limitations

The endpoint identity bind mount is read-only. Agent credential rotation or re-enrollment requires a controlled maintenance procedure.

The original endpoint container remains stopped and preserved for rollback. The migrated endpoint currently belongs to a separate Compose project.

A complete fresh installation on an independent environment has not yet been validated.
