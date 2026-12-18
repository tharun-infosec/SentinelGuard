# SG-TEST-012 — Final End-to-End Integration and Regression Validation

## Objective

Validate the complete SentinelGuard security monitoring,
investigation, controlled incident response and reporting
workflow following endpoint migration and unified
Docker Compose deployment.

## Test Environment

- Date: December 8, 2026
- Host environment: Kali Linux on VirtualBox
- Allocated memory: 8 GiB
- Allocated processors: 4 vCPUs
- Wazuh version: 4.14.10
- Suricata version: 8.0.8
- Python version: 3.13.3
- Endpoint image: sentinelguard-endpoint:1.5
- Collector image: sentinelguard-collector:1.0
- Sensor image: sentinelguard-suricata:1.0
- Response client image: sentinelguard-endpoint:1.4
- Compose project: infrastructure
- Laboratory network: sentinelguard-lab

## 1. External Endpoint Recovery Backup

The protected endpoint recovery archive was encrypted
using GPG symmetric encryption with AES-256.

The encrypted archive and its checksum manifest were
transferred to the Windows host outside the Kali VM.

Archive size: 49,261,729 bytes.

SHA-256 verification succeeded on both the Kali guest
and Windows host.

The external archive remains private and is excluded
from the public repository.

This backup protects the original endpoint recovery
material but does not constitute a complete project
or disaster recovery backup.

Result: PASS

## 2. Unified Infrastructure Deployment

The original endpoint authentication identity was
preserved during migration.

The original v1.3 container was removed after backup
verification and operational recovery testing.

The v1.5 endpoint, Suricata sensor and Wazuh collector
were deployed under the same infrastructure Compose
project.

The preserved endpoint and recovery validation
containers remained stopped to prevent duplicate
Wazuh authentication identities.

Verification results:

- Compose configuration validation: successful
- Endpoint agent ID 002: Active
- Collector agent ID 003: Active
- Authentication log ownership: syslog:adm
- Authentication log permissions: 0640
- Normal HTTP connectivity: 200
- Runtime authentication identity: read-only mount

Result: PASS

## 3. Integrated Security Detection

A controlled HTTP request was generated against:

    /sg-ids-test-unified-final

The request returned HTTP status 404 and generated
both network and endpoint security alerts.

### Network Detection

- Detection engine: Suricata
- Signature ID: 1000001
- Wazuh rule ID: 86601
- Wazuh rule level: 3
- Reporting agent ID: 003
- Source IP: 172.19.0.5
- Destination IP: 172.19.0.3
- Alert ID: 1796713610.3649
- Priority: P4
- Category: network_detection
- Event type: lab_test_marker

### Endpoint Detection

- Detection source: Nginx access log
- Wazuh rule ID: 31101
- Wazuh rule level: 5
- Reporting agent ID: 002
- Alert ID: 1796713610.5814
- Priority: P3
- Category: web_security

Both alerts were successfully processed by Wazuh and
stored in the SentinelGuard SQLite database.

The alerts represent correlated observations of a
controlled HTTP request, not proof of exploitation.

Result: PASS

## 4. Automated Alert Processing

The live alert export and historical recovery timers
were activated.

Both final integration alerts were successfully
normalized, classified and stored.

Database queries confirmed exactly one stored record
for each of the two integration alert IDs.

The network alert was assigned priority P4 and the
endpoint web alert was assigned priority P3.

Final database statistics confirmed 394 stored alerts
and 394 distinct fingerprints.

Result: PASS

## 5. SOC Dashboard Acceptance

All eight final dashboard acceptance checks passed.

The dashboard displayed security alert statistics,
priority distributions, recent alerts, filtering and
investigation management functionality.

Chromium was used for dashboard validation because
of the previously documented Firefox compatibility
issue.

The selected network detection alert was transitioned
from new to investigating.

The investigation update was persisted in SQLite
and displayed in the investigation history.

Result: PASS

## 6. Controlled Incident Response

The existing disposable response client was reused
to preserve its container identity and audit history.

Security restrictions were verified before execution:

- Non-root user: 65534:65534
- Privileged mode: disabled
- Read-only root filesystem: enabled
- Linux capabilities: all dropped
- No new privileges: enabled
- Mounted volumes: none
- Dedicated response target label: response-test-client
- Authorized network: sentinelguard-lab

### Baseline Connectivity

The response client was started successfully.

- Running: true
- OOMKilled: false
- Restart count: 0
- Client IP: 172.19.0.5
- HTTP connectivity: 200

### Containment Dry Run

The response policy validated the exact container
identity, authorized network and requested action.

No network changes were executed during the dry run.

HTTP connectivity remained available.

### Authorized Containment

The operator explicitly approved the containment
action using the required confirmation phrase.

- Response audit record: 4
- Associated alert ID: 1796713610.3649
- Response status: succeeded
- Container running: true
- Network memberships: none
- HTTP result: 000
- Curl exit code: 7
- Recorded execution interval: 258 milliseconds

The collector retained HTTP 200 connectivity to
the monitored endpoint during containment.

### Authorized Restoration

The operator explicitly approved restoration through
the SentinelGuard response CLI.

- Response audit record: 5
- Associated alert ID: 1796713610.3649
- Response status: succeeded
- Container running: true
- Network membership: restored
- Restored IP: 172.19.0.5
- HTTP result: 200
- Curl exit code: 0
- Recorded execution interval: 215 milliseconds

The original container identity was preserved.

A separate restoration dry-run result was not
recorded during this final validation.

Actual restoration and post-execution connectivity
verification were successful.

Result: PASS

## 7. Investigation Closure

The selected network detection alert was transitioned
through the complete investigation lifecycle:

    new -> investigating -> resolved

Investigation records:

- Record 3: new to investigating
- Record 4: investigating to resolved
- Analyst identifier: lab-analyst

The investigation notes documented the controlled
test marker, correlated endpoint detection, successful
containment and audited restoration.

The final alert status was verified directly in SQLite.

No actual security compromise was established.

Result: PASS

## 8. Incident Reporting

The reporting engine generated Markdown and HTML
reports for the resolved network detection alert.

Report contents included:

- Executive summary
- Alert identification
- Asset and network details
- Classification and MITRE ATT&CK information
- Investigation history
- Associated response history
- Recommended remediation
- Incident conclusion
- Limitations and data quality

The generated reports contained two investigation
records and two associated response records.

Both report files were created with permissions 0600.

The reports were excluded from version control
through the data directory exclusion.

HTML rendering was verified using Chromium.

Selected report screenshots were retained as
laboratory evidence.

The original generated reports remain private.

Result: PASS

## 9. Full Regression Testing

The final project version was tested against
all 168 previously defined regression checks.

| Test module | Checks | Passed |
| --- | ---: | ---: |
| Alert normalization | 21 | 21 |
| Alert classification | 21 | 21 |
| Database operations | 23 | 23 |
| Alert ingestion | 18 | 18 |
| Dashboard filters | 16 | 16 |
| Dashboard data access | 12 | 12 |
| Investigation management | 21 | 21 |
| Response policy | 5 | 5 |
| Response audit | 15 | 15 |
| Response service | 4 | 4 |
| Response locking | 3 | 3 |
| Report exporter | 9 | 9 |
| Total | 168 | 168 |

All six regression batches returned exit code 0.

Python dependency validation reported no broken
requirements.

No failures or errors were observed within the
defined regression test coverage.

Snapshot-dependent response tests used previously
captured laboratory inspection data.

Live containment and restoration were verified
separately against the running environment.

Result: PASS

## 10. Final Database Verification

Final measurement:

    2026-12-08 12:31:09 UTC

| Metric | Observed value |
| --- | ---: |
| Total alerts | 394 |
| Distinct fingerprints | 394 |
| Duplicate fingerprints | 0 |
| P1 alerts | 0 |
| P2 alerts | 2 |
| P3 alerts | 156 |
| P4 alerts | 236 |
| New alerts | 392 |
| Resolved alerts | 2 |
| Investigation audit records | 4 |
| Successful response audit records | 5 |

SQLite integrity check returned ok.

No foreign key violations were reported.

The remaining new alerts were not individually
investigated during this validation.

Result: PASS

## 11. Final Runtime Verification

All seven expected containers were running.

Both live export and historical recovery timers
were active.

Docker Compose configuration validation returned
exit code 0.

### Container Resource Measurements

| Container | Memory usage | CPU usage |
| --- | ---: | ---: |
| Endpoint | 39.04 MiB | 0.11% |
| Response client | 10.91 MiB | 0.00% |
| Collector | 22.01 MiB | 0.05% |
| Suricata | 35.89 MiB | 0.66% |
| Wazuh dashboard | 213 MiB | 0.02% |
| Wazuh manager | 720 MiB | 0.41% |
| Wazuh indexer | 1.345 GiB | 0.42% |

Combined custom laboratory container memory usage:
approximately 107.85 MiB.

### Virtual Machine Resources

- Total available RAM capacity: 7.8 GiB
- Used RAM: 4.9 GiB
- Available RAM: 2.8 GiB
- Swap usage: 213 MiB of 953 MiB
- Root filesystem usage: 70%
- Available disk space: approximately 23 GiB

These measurements represent a point-in-time
observation, not a sustained performance benchmark.

The Wazuh manager exhibited substantial cumulative
block I/O during laboratory operation.

Result: PASS within the observed runtime scope.

## 12. Evidence

Final integration evidence is stored under:

    evidence/08-final-integration/

- [Investigation audit history](../evidence/08-final-integration/01-investigation-audit-history.png)
- [Correlated security alerts](../evidence/08-final-integration/02-correlated-security-alerts.png)
- [Security overview](../evidence/08-final-integration/03-security-overview.png)
- [Investigation update](../evidence/08-final-integration/04-investigation-update.png)
- [Filtered network alert](../evidence/08-final-integration/05-filtered-network-alert.png)
- [Resolved investigation history](../evidence/08-final-integration/06-resolved-investigation-history.png)

- [Report overview](../evidence/08-final-integration/07-final-incident-report-overview.png)
- [Alert identification](../evidence/08-final-integration/08-final-incident-identification.png)
- [Response history](../evidence/08-final-integration/09-final-incident-response-history.png)

All nine integration captures are included. Selected fields are masked in the report samples.

## Limitations

- Testing was conducted in an authorized local
  laboratory, not a production environment.
- Detection alerts do not independently establish
  successful exploitation or compromise.
- Response actions require explicit human approval.
- Containment is restricted to the designated
  disposable Docker response client.
- Response associations use manually supplied alert
  references and do not establish verified attribution.
- Analyst and operator identifiers are self-reported.
- Audit records are not independently tamper-proof.
- Regression results cover defined test cases and
  do not establish comprehensive security coverage.
- Some verification scripts depend on private
  laboratory inspection snapshots.
- Authenticated Wazuh indexer cluster health was
  not independently revalidated in this final stage.
- A completely fresh installation from scratch
  has not been validated.
- Endpoint recovery was tested against the existing
  Wazuh infrastructure, not a complete disaster
  recovery environment.
- External endpoint recovery backup is not a
  substitute for a complete project backup.
- Repository publication and final security review
  remain separate release preparation activities.

## Final Result

PASS — Final functional integration and defined
regression validation completed successfully.

SentinelGuard demonstrated the complete laboratory
workflow from security event detection through
automated alert processing, investigation, controlled
containment, restoration and incident reporting.

All 168 defined regression checks passed.

The project is ready for final documentation,
repository security review, backup and release
preparation.
