# SG-TEST-010 — Endpoint Migration and Regression Validation

## Test Status

PASS — All eight defined migration regression checks passed.

## Test Date

2026-12-07

## Objective

Validate migration of the SentinelGuard endpoint to image version 1.5 while preserving its Wazuh agent identity, security monitoring functionality, service reliability and network detection integration.

## Environment

- Ubuntu 24.04 LTS container
- Endpoint image: sentinelguard-endpoint:1.5
- Wazuh version: 4.14.10
- Suricata version: 8.0.8
- Docker Compose
- Internal Docker network: sentinelguard-lab
- Endpoint agent ID: 002
- Collector agent ID: 003

## Migration Procedure

1. Inspect the original endpoint container.
2. Back up the existing Wazuh agent identity.
3. Prepare protected identity and runtime directories.
4. Configure a read-only identity bind mount.
5. Preserve the original endpoint container for rollback.
6. Deploy endpoint image version 1.4.
7. Identify and resolve the authentication log permission defect.
8. Build and deploy endpoint image version 1.5.
9. Perform functional and restart regression tests.
10. Restore and validate network monitoring integration.

## Regression Test Results

| Test | Expected Result | Actual Result |
|---|---|---|
| Agent identity preservation | Agent 002 retained | PASS |
| SSH authentication monitoring | Rule 5710 | PASS |
| FIM creation | Rule 554 | PASS |
| FIM modification | Rule 550 | PASS |
| FIM deletion | Rule 553 | PASS |
| Web monitoring | HTTP 200 and rule 31101 for HTTP 404 | PASS |
| Graceful shutdown and restart | Exit 0 and successful reconnection | PASS |
| Suricata integration | Signature 1000001 and rule 86601 | PASS |

## Recorded Alert Evidence

All timestamps are UTC.

| Event | Alert ID | Rule | Level |
|---|---|---|---|
| SSH invalid user | 1796622406.7109 | 5710 | 5 |
| File creation | 1796622473.7683 | 554 | 5 |
| File modification | 1796622705.8409 | 550 | 7 |
| File deletion | 1796622792.9679 | 553 | 7 |
| HTTP 404 | 1796622863.10397 | 31101 | 5 |
| Post-restart SSH | 1796623665.14467 | 5710 | 5 |
| Integration HTTP alert | 1796623975.15397 | 31101 | 5 |
| Integration IDS alert | 1796623975.15856 | 86601 | 3 |

## File Integrity Verification

Test file:

`/opt/sentinelguard/monitored/sg-v15-fim-test.txt`

Initial file size: 39 bytes.

Initial SHA-256:

`9bdd771423608b6f093cf2c49a70d1e067f7806d22458bb650432282878bb6ac`

Modified file size: 76 bytes.

Modified SHA-256:

`a0fc36d576e2cda372fea13931930faef4db8a5644b9141ebcadce4174a67a0f`

The creation and modification hashes matched the corresponding Wazuh alert metadata.

File deletion was confirmed locally and through Wazuh rule 553.

## Graceful Shutdown and Restart

- Shutdown duration: 1.28 seconds
- Exit code: 0
- OOMKilled: false
- Authentication log owner: syslog
- Authentication log group: adm
- Authentication log mode: 0640
- Agent 002 successfully reconnected.
- HTTP connectivity returned status 200.
- Post-restart SSH detection succeeded.

## Observed Detection Latency

| Event | Observed Latency |
|---|---|
| Fresh endpoint SSH detection | 0.707 seconds |
| Post-restart SSH detection | 0.810 seconds |
| Suricata to Wazuh detection | 0.814 seconds |

These values represent individual observations rather than benchmark averages.

## Network Integration

Controlled HTTP request:

`/sg-ids-test-v15-regression`

- HTTP response: 404
- Suricata signature ID: 1000001
- Flow ID: 1847732685618265
- Suricata action: allowed
- Wazuh collector rule: 86601
- Endpoint web rule: 31101

The same controlled HTTP request produced independent endpoint and network alerts.

Suricata operated as a passive IDS and did not block the request.

## Final Safety Audit

- All six core containers running.
- Endpoint, collector and Suricata reported no OOM termination.
- Automatic restart counts were zero for the three custom containers.
- Endpoint identity backup matched the runtime identity.
- Original endpoint container remained stopped.
- Automation timers remained inactive.
- Tracked Git changes passed whitespace validation.

## Observed Resource Usage

| Resource | Observed Value |
|---|---|
| VM RAM | 7.8 GiB |
| Available RAM | 3.4 GiB |
| Swap usage | 0 bytes |
| Available disk space | 23 GiB |
| Endpoint memory | 29.8 MiB |
| Collector memory | 28.21 MiB |
| Suricata memory | 48.45 MiB |

Resource measurements represent a single runtime snapshot.

## Related Defects

- SG-ISSUE-003: Stale runtime PID files during endpoint restart.
- SG-ISSUE-008: Authentication log permission failure during fresh container initialization.

Both defects passed regression testing on endpoint version 1.5.

## Deployment and Rollback Considerations

The migrated endpoint belongs to the Compose project `sentinelguard-endpoint-v14`.

Suricata and the collector remain under the original Compose project `infrastructure`.

The original endpoint is preserved as `sentinelguard-endpoint-pre-v14`.

Both endpoint containers must never run simultaneously with the same Wazuh agent identity.

General Compose startup and teardown commands must be avoided until the deployment arrangement is finalized.

## Limitations

- A complete independent fresh installation remains unverified.
- Agent credential rotation requires a controlled maintenance procedure.
- The rollback container has been preserved but rollback execution has not been tested.
- Suricata interface configuration warnings remain under restricted capabilities.
- The tests use controlled laboratory events rather than real malicious activity.
- Final automation, dashboard, response and reporting integration validation remains pending.

## Conclusion

Endpoint migration to version 1.5 successfully preserved the existing Wazuh agent identity and passed all eight defined regression checks.

The endpoint demonstrated successful authentication monitoring, file integrity monitoring, web monitoring, graceful restart and integration with Suricata.

Final project acceptance requires deployment documentation and complete end-to-end validation.
