# SG-TEST-008 — Controlled Incident Response

## 1. Test Overview

- Project: SentinelGuard
- Test date: 2026-12-06
- Environment: Isolated Docker laboratory
- Component: Human-approved incident response
- Overall result: PASS for tested scenarios

## 2. Objective

Validate controlled network containment and restoration
of a dedicated laboratory client using Python, Docker,
SQLite and explicit operator approval.

The response system must protect monitoring infrastructure,
prevent unauthorized execution, verify network state and
preserve persistent audit records.

## 3. Components

- response/policy.py: Target validation
- response/audit.py: Persistent response auditing
- response/audit_schema.sql: SQLite audit schema
- response/executor.py: Docker command execution
- response/service.py: Response orchestration
- response/locking.py: Concurrent execution protection
- response/cli.py: Operator approval interface

## 4. Laboratory Environment

- Network: sentinelguard-lab
- Network type: Internal Docker bridge
- Subnet: 172.19.0.0/16
- Target: sentinelguard-response-client
- Target IP during testing: 172.19.0.5
- Monitored endpoint IP: 172.19.0.3
- Operator: lab-analyst

The dedicated response client runs as a non-root user,
with a read-only root filesystem and all Linux
capabilities dropped.

Containment is restricted to this designated test client.

## 5. Detection Evidence

An authorized HTTP request containing the SentinelGuard
test marker generated a Suricata network alert.

- Suricata signature ID: 1000001
- Wazuh rule ID: 86601
- Wazuh alert ID: 1796561292.6482
- Wazuh agent: sentinelguard-collector
- Wazuh severity level: 3

The alert represents a controlled laboratory simulation,
not an actual compromised system.

The operator manually supplied the alert reference
when requesting containment.

## 6. Response Workflow

1. Inspect the designated container and laboratory network.
2. Validate the full container identity and safety policy.
3. Display the proposed action.
4. Require explicit execution mode and operator confirmation.
5. Acquire an exclusive execution lock.
6. Revalidate the target before execution.
7. Persist a pending response request.
8. Execute Docker network disconnection or reconnection.
9. Verify the resulting network membership.
10. Finalize the persistent response audit record.

The CLI holds the execution lock throughout the approval
and execution workflow.

## 7. Acceptance Test Results

| Test | Observed result | Status |
|---|---|---|
| Dry-run validation | No containment executed | PASS |
| Incorrect approval | Rejected with exit code 1 | PASS |
| Protected endpoint rejection | Target rejected | PASS |
| Incorrect container identity | Target rejected | PASS |
| Unsupported action | Action rejected | PASS |
| Invalid restoration state | Action rejected | PASS |
| Approved containment | Network disconnected | PASS |
| Independent connectivity test | HTTP 000, curl exit 7 | PASS |
| Container preservation | Container remains running | PASS |
| Approved restoration | Network reconnected | PASS |
| Restored connectivity | HTTP 200, curl exit 0 | PASS |
| Persistent audit records | Three successful records | PASS |
| Database integrity | SQLite integrity check OK | PASS |
| Concurrent execution lock | Competing acquisition rejected | PASS |
| Pending request safeguard | Further execution blocked | PASS |
| Uncertain request safeguard | Further execution blocked | PASS |
| Infrastructure health | Seven containers running | PASS |
| Agent availability | Both SentinelGuard agents active | PASS |
| Runtime file permissions | Database and lock mode 600 | PASS |
| Git exclusions | Sensitive runtime files ignored | PASS |

## 8. Persistent Audit Results

All timestamps are UTC.

| Record | Action | Requested | Completed | Duration |
|---|---|---|---|---|
| 1 | Contain | 13:03:26.214 | 13:03:26.484 | 270 ms |
| 2 | Contain | 13:05:58.452 | 13:05:58.691 | 239 ms |
| 3 | Restore | 13:06:11.969 | 13:06:12.197 | 228 ms |

- Successful containment records: 2
- Successful restoration records: 1
- Pending records: 0
- Uncertain records: 0
- Average recorded execution duration: 245.7 ms

These durations measure the interval between recording
an approved request and finalizing its outcome.

They do not represent complete incident detection-to-response
latency or production performance benchmarks.

## 9. Manual Restoration Observation

After the first successful audited containment, the
laboratory client was manually reconnected using Docker.

This restored connectivity but bypassed the response
audit system.

The original containment record was preserved.

A second containment operation and subsequent restoration
were then successfully completed through the audited CLI.

This demonstrates that direct administrative Docker
operations are outside the application audit boundary.

## 10. Regression and Safety Verification

| Verification suite | Passed |
|---|---:|
| Existing Python unit tests | 132 |
| Response policy checks | 5 |
| Response audit checks | 15 |
| Execution locking checks | 3 |
| Response service checks | 4 |
| Total | 159 |

All listed checks passed.

The total combines automated unit tests and separate
verification checks. It is not a code coverage measurement.

## 11. Final Infrastructure State

- Running containers: 7
- SentinelGuard endpoint agent: Active
- SentinelGuard collector agent: Active
- Response client: Connected
- Endpoint HTTP connectivity: 200
- Response database integrity: OK

Agent 001 is a previously disconnected legacy agent
and is unrelated to the response test.

## 12. Recovery Procedure

If execution is interrupted or an outcome is uncertain:

1. Stop further automated response requests.
2. Review the persistent response audit history.
3. Inspect the actual container and network state.
4. Confirm the exact target identity.
5. Perform authorized manual recovery only if necessary.
6. Record the recovery action separately.
7. Preserve the original audit database for investigation.

Do not blindly retry an uncertain operation or delete
unresolved audit records.

A dedicated reconciliation workflow is not implemented.

## 13. Security Boundaries and Limitations

- The response mechanism is restricted to a dedicated
  disposable Docker laboratory client.
- Human approval is mandatory for CLI execution.
- Alert references are manually supplied and are not
  validated against the alert database.
- Operator identity is self-reported.
- Rejected approvals are not persistently audited.
- The file lock protects cooperating CLI processes.
- Direct Docker operations bypass application safeguards.
- SQLite audit records are not cryptographically
  tamper-evident.
- Docker inspection and execution are separate operations,
  leaving a potential state-change race.
- Pending or uncertain records block further execution.
- Automatic reconciliation is not implemented.
- Automatic alert-triggered remediation is not implemented.
- Production-grade authorization and high availability
  are outside the current laboratory scope.

## 14. Evidence

### Persistent Response Audit

![Response audit history](../evidence/06-incident-response/SG-TEST-008-01-response-audit-history.png)

### Response Safety Verification

![Response safety verification](../evidence/06-incident-response/SG-TEST-008-02-response-safety-verification.png)

### Restored Infrastructure Health

![Restored infrastructure health](../evidence/06-incident-response/SG-TEST-008-03-restored-infrastructure-health.png)

### Response Audit Verification

![Response audit verification](../evidence/06-incident-response/SG-TEST-008-04-response-audit-verification.png)

## 15. Conclusion

SentinelGuard successfully demonstrated human-approved,
automatically executed and persistently audited network
containment and restoration within an isolated laboratory.

The tested response operations preserved monitoring
infrastructure availability and restored client connectivity.

All defined acceptance scenarios passed, subject to the
documented security boundaries and limitations.
