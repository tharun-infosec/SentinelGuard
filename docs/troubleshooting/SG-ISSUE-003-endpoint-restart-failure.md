# SG-ISSUE-003 — Endpoint Restart Failure

## 1. Issue Information

- Project: SentinelGuard
- Date: 2026-12-04
- Component: Monitored Ubuntu endpoint
- Original image: sentinelguard-endpoint:1.3
- Corrected image: sentinelguard-endpoint:1.4
- Status: Runtime repair validated; corrected image built

## 2. Problem Description

Following a controlled laboratory shutdown and subsequent VM startup, the endpoint container failed to initialize.

Rsyslog reported an existing PID file and terminated with error -3000.

The endpoint container exited with code 1, resulting in the disconnection of Wazuh Agent 002 and interruption of endpoint monitoring.

## 3. Root Cause Analysis

The original startup script launched multiple background services before replacing itself with the Nginx process using exec.

The script did not implement explicit shutdown coordination for the remaining services.

Runtime PID files persisted in the container filesystem after shutdown. The retained rsyslog PID file prevented successful service initialization during the subsequent restart.

Investigation confirmed:

- Container exit code 1.
- OOMKilled was false.
- Existing rsyslog, SSH, Nginx and Wazuh PID files.
- Wazuh Agent 002 was disconnected.
- No evidence of an out-of-memory termination.

The exact PID reuse behavior was not independently established.

## 4. Backup and Recovery Precautions

Before modifying the container, the original startup script and Wazuh authentication identity were backed up in a protected local directory.

Backup location:

data/backups/endpoint-restart-fix/

Authentication material was excluded from version control.

The existing endpoint container was preserved to avoid unnecessary loss of logs, configuration and agent identity.

## 5. Corrective Actions

The startup script was redesigned to:

- Remain as PID 1.
- Handle SIGTERM and SIGINT signals.
- Check for unexpected running services.
- Remove stale rsyslog, SSH and Nginx PID files before initialization.
- Validate service configurations before startup.
- Start required services in a controlled sequence.
- Request graceful Nginx termination.
- Stop Wazuh using its native control utility.
- Send termination signals to SSH and rsyslog.
- Wait for SSH and rsyslog termination with bounded polling.
- Report shutdown timeout warnings.

Wazuh's native startup utility successfully removed its own stale PID files. Additional manual Wazuh PID cleanup was therefore unnecessary.

## 6. Verification Results

| Verification | Result |
|---|---|
| Bash syntax validation | PASS |
| Script ownership and permissions | PASS |
| Source and deployed script checksum | PASS |
| Endpoint startup | PASS |
| Rsyslog initialization | PASS |
| SSH service availability | PASS |
| Nginx HTTP response | HTTP 200 |
| Wazuh daemon initialization | PASS |
| Agent 002 reconnection | PASS |
| Authentication identity preservation | PASS |
| Controlled restart regression | PASS |
| Refined shutdown duration | 2.36 seconds |
| Container shutdown exit code | 0 |
| OOMKilled | False |
| Complete PID file removal | Not met |
| Corrected Docker image build | PASS |

## 7. Corrected Image

Image: sentinelguard-endpoint:1.4

Image ID:

sha256:f1b4308bdc893f7abc034f42ef6d395ae9a2304ad3b8e4d80ea4353b6a2f9c4b

Build duration: 34.6 seconds

Image size: 136277304 bytes

Startup script SHA-256:

6b70d4a05d370a384ed524bbe04f7ca1f77c7ed674c9d7d2dd8d605afb0fd173

The embedded script was independently inspected using a temporary container without network access.

The original image was retained as a fallback.

## 8. Known Limitations

- The rsyslog PID file remained after the refined shutdown test.
- The startup procedure successfully handled this residual file during the subsequent restart.
- Complete service supervision and automatic recovery from individual daemon failures are not implemented.
- Nginx and Wazuh shutdown operations do not have independent internal timeouts.
- Cleanup failures may not be reflected in the container exit code.
- The running endpoint remains based on image version 1.3 with the corrected script manually deployed.
- Image version 1.4 has passed build and static inspection checks but has not yet undergone a complete deployment lifecycle test.
- Future container recreation requires careful preservation or re-enrollment of the Wazuh authentication identity.

## 9. Lessons Learned

- A running container does not necessarily indicate that every internal service is healthy.
- PID 1 and signal handling are important considerations in multi-service containers.
- Stale runtime files can prevent successful service initialization.
- Authentication identities must be protected during infrastructure recovery.
- Successful recovery should be followed by regression testing.
- Runtime repairs should be incorporated into reproducible infrastructure source files.
- Known limitations should be documented rather than concealed.

## 10. Conclusion

The original endpoint restart failure was successfully resolved in the existing container.

Repeated controlled restarts confirmed successful service initialization, HTTP availability and Wazuh agent reconnection without changing the original authentication identity.

The corrected startup script was incorporated into image version 1.4. Full migration to the corrected image remains pending.
