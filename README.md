# SentinelGuard

**SOC lab on Kali Linux • Wazuh, Suricata, Docker, Python, SQLite and Streamlit**

I built SentinelGuard to investigate a question an analyst faces during triage. When two alerts arrive together, what evidence connects them?

In a controlled HTTP test, Suricata detected a marker and the endpoint logged a web error. I compared the source and timing, documented the investigation and closed the alert as a lab test. I also tested human-approved containment of a designated Docker client, restored connectivity and checked service health.

[Follow the investigation with screenshots](docs/lab-case-study.md) · [Review the architecture](docs/architecture.md) · [Run the demo](docs/demo-guide.md)

## What I verified

| Check | Result from the 8 December 2026 lab run |
|---|---|
| Alert storage | 394 stored alerts with 394 distinct fingerprints |
| Investigation status | 392 new and 2 resolved |
| Response audit | 5 successful audit records |
| Regression checks | 168 of 168 passed |

The [final integration record](tests/SG-TEST-012-final-integration.md) documents these results. The earlier dashboard captures show **392 total alerts**. The final database contained **394 alerts**, with 392 still marked new. These counts measure alert records, not confirmed incidents.

**Troubleshooting highlight.** A connected agent missed SSH events after an endpoint rebuild. I traced the gap to log ownership, corrected the startup permissions and verified detection after a restart. [See the diagnosis and retest](docs/troubleshooting/SG-ISSUE-008-auth-log-permissions.md).

**Scope.** I tested this workflow in an existing Wazuh environment. A complete infrastructure rebuild and production deployment remain unverified.

## Project Objectives

- Collect and analyze endpoint and network security telemetry.
- Detect suspicious activities using Wazuh and Suricata.
- Automate alert enrichment and incident prioritization.
- Store structured incident records using SQLite.
- Visualize security incidents using Streamlit.
- Implement human-approved and reversible containment.
- Validate security controls through controlled lab simulations.
- Document deployment, troubleshooting and recovery procedures.

## Technology Stack

| Technology | Purpose | Status |
|---|---|---|
| Kali Linux | Laboratory operating system | Implemented |
| Ubuntu 24.04 LTS | Monitored endpoint | Implemented |
| Docker | Containerized infrastructure | Implemented |
| Docker Compose | Service orchestration | Implemented |
| Wazuh 4.14.10 | SIEM and endpoint monitoring | Implemented |
| Suricata 8.0.8 | Network intrusion detection | Implemented |
| OpenSSH | Authentication telemetry | Implemented |
| Nginx | Web security telemetry | Implemented |
| rsyslog | System log collection | Implemented |
| Python 3.13.3 | Alert processing and automation | Implemented |
| SQLite 3.46.1 | Structured alert storage | Implemented |
| Bash | Secure alert export and recovery | Implemented |
| systemd | Scheduled automation | Implemented |
| Streamlit 1.68.0 | SOC dashboard and investigation management | Implemented |
| Pandas 3.1.2 | Structured alert analysis | Implemented |
| Plotly 7.2.0 | Interactive security visualizations | Implemented |
| Git | Version control | Implemented |

## Current Architecture

```mermaid
flowchart TD
    T[Authorized Test Client] --> E[Ubuntu Endpoint]
    E --> L[SSH and Nginx Logs]
    E --> F[File Integrity Monitoring]
    L --> A[Wazuh Endpoint Agent]
    F --> A
    T -. Lab Network Traffic .-> S[Suricata IDS]
    S --> J[EVE JSON Events]
    J --> C[Wazuh Collector]
    A --> M[Wazuh Manager]
    C --> M
    M --> I[Wazuh Indexer]
    D[Wazuh Dashboard] --> I
    D --> M
    M --> X[Live and Historical Exporters]
    X --> P[Python Normalization and Classification]
    P --> DB[SQLite Alert Database]
    DB --> UI[Streamlit SOC Dashboard]
    UI --> INV[Controlled Investigation Management]
    INV --> DB
    UI -. Manual analyst review .-> OP[Human Operator]
    OP --> RCLI[Controlled Response CLI]
    RCLI --> RP[Target Validation and Execution Lock]
    RP --> RA[SQLite Response Audit]
    RP --> EX[Docker Response Executor]
    EX --> RC[Dedicated Response Test Client]
    EX --> RA
```

The endpoint agent and dedicated network log collector
forward security telemetry to the Wazuh Manager.

Suricata passively monitors the laboratory Docker bridge
and generates structured network security events.

For detailed architecture and security boundaries, see
[System Architecture](docs/architecture.md).

## Implemented Capabilities

### Endpoint Security Monitoring

- SSH invalid-user authentication detection.
- Repeated SSH authentication event correlation.
- Real-time file creation, modification and deletion monitoring.
- Centralized authentication and application log collection.

### Web Security Monitoring

- HTTP 404 event detection.
- SQL injection signature detection.
- Cross-site scripting signature detection.
- Repeated web error event correlation.

### Network Security Monitoring

- Passive network traffic inspection using Suricata.
- Custom HTTP detection signature.
- Structured EVE JSON event generation.
- Dedicated Wazuh network log collector.
- Centralized network security alert investigation.

### Infrastructure Reliability

- Dynamic Docker network discovery.
- Portable Suricata configuration generation.
- Persistent collector authentication identity.
- Restricted sensor container capabilities.
- Read-only configuration and collector log mounts.
- Endpoint restart recovery and graceful shutdown improvements.
- Post-Compose and post-reboot detection regression testing.
- Persistent endpoint authentication identity using a read-only bind mount.
- Endpoint v1.5 migration and functional regression validation.
- Unified Compose deployment of endpoint, sensor and collector.
- Verified endpoint filesystem recovery and encrypted external backup.

### Automated Alert Processing

- Structured Wazuh alert normalization.
- Rule-based classification and P1-P4 prioritization.
- Investigation recommendations.
- Persistent SQLite alert storage.
- SHA-256 fingerprint-based deduplication.
- Scheduled live ingestion using systemd.
- Historical JSON and gzip archive recovery.
- Investigation status preservation during replay.
- Privileged exporter and unprivileged ingestion separation.
- Atomic export publication and failure handling.

For implementation details, see
[Alert Automation Architecture](docs/alert-automation.md).

### SOC Dashboard and Investigation Management

- Interactive security overview and alert metrics.
- Priority and category distribution charts.
- Historical security alert timeline.
- Multi-category filtering and literal alert search.
- Detailed alert investigation and MITRE ATT&CK context.
- Controlled investigation status transitions.
- Mandatory analyst labels and investigation notes.
- Persistent investigation history.
- Transactional status updates and audit record insertion.
- Stale status update rejection.
- Read-only monitoring database connections.
- Investigation state preservation during historical replay.

The dashboard runs locally at http://127.0.0.1:8501.

Chromium is the validated browser for this laboratory.

See [SOC Dashboard Validation](tests/SG-TEST-007-soc-dashboard.md)
for implementation verification and test evidence.

### Controlled Incident Response

- Dedicated disposable response test client.
- Exact container identity and network validation.
- Protected infrastructure target rejection.
- Dry-run execution by default.
- Explicit human approval before network changes.
- Mandatory operator label and response reason.
- Exclusive execution locking.
- Automated Docker network containment and restoration.
- Post-execution network membership verification.
- Persistent SQLite response audit history.
- Pending and uncertain response execution safeguards.

The response CLI runs separately from the SOC dashboard.
The operator manually reviews alerts and authorizes actions.

The dashboard does not receive privileged Docker access.

See [Incident Response Validation](tests/SG-TEST-008-incident-response.md)
for detailed verification results and security limitations.

### Incident Reporting

- Read-only retrieval of security alerts.
- Investigation history integration.
- Associated incident response history retrieval.
- Structured nine-section incident reports.
- Markdown and standalone HTML export.
- UTC report generation timestamps.
- Private report storage with restricted permissions.
- Unique filenames and overwrite prevention.
- Targeted rendering and filesystem security safeguards.
- Explicit reporting limitations and data quality warnings.

Reports are generated on demand through a dedicated CLI.

See [Incident Reporting Validation](tests/SG-TEST-009-incident-reporting.md)
for detailed verification results and limitations.

## Validated Detection, Automation, Response and Reporting Scenarios

| Test | Scenario | Result |
|---|---|---|
| SG-TEST-001 | SSH invalid-user detection | PASS |
| SG-TEST-002 | File creation, modification and deletion | PASS |
| SG-TEST-003 | Web security monitoring and correlation | PASS |
| SG-TEST-004 | Repeated SSH event correlation | PASS |
| SG-TEST-005 | Suricata detection and Wazuh integration | PASS |
| SG-TEST-006 | Alert automation and historical recovery | PASS |
| SG-TEST-007 | SOC dashboard and investigation management | PASS |
| SG-TEST-008 | Controlled incident response | PASS |
| SG-TEST-009 | Structured incident reporting | PASS |
| SG-TEST-010 | Endpoint migration and regression validation | PASS |
| SG-TEST-011 | Endpoint backup and operational recovery | PASS |
| SG-TEST-012 | Final end-to-end integration and regression | PASS |

All twelve documented test suites passed their defined
acceptance criteria.

Testing includes controlled positive detection scenarios,
benign traffic checks and infrastructure recovery regression.

Signature matches do not establish successful exploitation
or confirmed compromise.

## Detection Evidence

### SSH Event Correlation

![SSH correlation](evidence/03-threat-detection/SG-TEST-004-01-ssh-correlation-alert.png)

### Suricata and Wazuh Integration

![Network detection](evidence/03-threat-detection/SG-TEST-005-01-suricata-wazuh-integration.png)

### Post-Reboot Detection Regression

![Post-reboot detection](evidence/03-threat-detection/SG-TEST-005-03-post-reboot-integration.png)

## Observed Alert Delivery

| Integration scenario | Observed delay |
|---|---|
| Initial integration | 1.289 seconds |
| Post-Compose regression | 1.091 seconds |
| Post-reboot regression | 1.834 seconds |

These measurements represent individual observed timestamp
differences between Suricata detection and Wazuh alert
generation. They are not a formal performance benchmark.

## Automation Validation Results

Historical validation snapshot from December 6, 2026.

| Metric | Observed result |
|---|---|
| Python unit tests | 83/83 passed |
| Stored alerts | 353 |
| Unique fingerprints | 353 |
| Historical archive coverage | 346/346 (100%) |
| Automatically recovered shutdown alerts | 2 |
| Database integrity | OK |
| Foreign key violations | 0 |

### End-to-End Automation Latency

| Measurement | Observed delay |
|---|---|
| Suricata to Wazuh | 0.761 seconds |
| Wazuh IDS alert to database insertion | 8.068 seconds |
| Suricata to database insertion | 8.829 seconds |
| Wazuh web alert to database insertion | 7.307 seconds |

These are individual laboratory measurements, not
production performance guarantees.

### Automatic Historical Recovery

Original systemd execution results and follow-up verification
confirming 100% coverage of 346 historical alerts.

![Historical recovery](evidence/04-alert-automation/SG-TEST-006-03-automatic-historical-recovery.png)

### End-to-End Automation

Follow-up database verification of automatically ingested alerts,
recorded ingestion latencies, and 353 unique stored alerts.

![Automation verification](evidence/04-alert-automation/SG-TEST-006-04-end-to-end-automation.png)

## SOC Dashboard Validation

Historical validation snapshot from December 6, 2026.

| Metric | Observed result |
|---|---|
| Total stored alerts | 353 |
| P1 alerts | 0 |
| P2 alerts | 2 |
| P3 alerts | 135 |
| P4 alerts | 216 |
| New alerts | 352 |
| Resolved alerts | 1 |
| Investigation history records | 2 |
| Dashboard and investigation tests | 49/49 passed |
| Complete automated regression suite | 132/132 passed |
| Historical replay duplicates skipped | 346 |
| Database integrity | OK |
| Foreign key violations | 0 |

These records represent laboratory security alerts and
configuration findings, not confirmed security incidents.

### Security Overview

![SOC dashboard](evidence/05-soc-dashboard/SG-TEST-007-10-security-overview.png)

### Security Alert Timeline

![Alert timeline](evidence/05-soc-dashboard/SG-TEST-007-11-security-alert-timeline.png)

### Alert Investigation

![Alert investigation](evidence/05-soc-dashboard/SG-TEST-007-12-web-correlation-investigation.png)

### Investigation History

![Investigation history](evidence/05-soc-dashboard/SG-TEST-007-09-complete-investigation-history.png)

### Dashboard Startup

From the project root, using the existing Python environment
and initialized alert and investigation database:

```bash
source .venv/bin/activate
python -m pip install -r dashboard/requirements-lock.txt
PYTHONPATH=. python -m streamlit run dashboard/app.py
```

Open http://127.0.0.1:8501 in Chromium.

### Automated Regression Testing

```bash
python -m unittest discover -s tests -p 'test_*.py' -q
```

The automated tests use synthetic alerts and isolated
databases rather than the operational laboratory database.

## Incident Response Validation

Historical validation snapshot from December 6, 2026.

| Metric | Observed result |
|---|---|
| Successful containment records | 2 |
| Successful restoration records | 1 |
| Pending or uncertain records | 0 |
| Contained client HTTP connectivity | 000 (curl exit 7) |
| Restored client HTTP connectivity | 200 |
| Running containers after testing | 7 |
| Active SentinelGuard agents | 2 |
| Response database integrity | OK |
| Response-specific verification checks | 27/27 passed |
| Existing automated unit tests | 132/132 passed |
| Combined verification checks | 159/159 passed |

### Observed Response Execution Duration

| Operation | Duration |
|---|---|
| First containment | 270 ms |
| Second containment | 239 ms |
| Audited restoration | 228 ms |
| Average recorded duration | 245.7 ms |

These measurements cover the interval between recording
an approved response request and finalizing its outcome.

They are individual laboratory observations, not
production performance benchmarks.

### Response Audit History

![Response audit history](evidence/06-incident-response/SG-TEST-008-01-response-audit-history.png)

### Response Safety Verification

![Response safeguards](evidence/06-incident-response/SG-TEST-008-02-response-safety-verification.png)

### Restored Infrastructure Health

![Restored infrastructure](evidence/06-incident-response/SG-TEST-008-03-restored-infrastructure-health.png)

### Response Audit Verification

![Audit verification](evidence/06-incident-response/SG-TEST-008-04-response-audit-verification.png)

### Response CLI

From the project root, activate the Python environment:

```bash
source .venv/bin/activate
python -m response.cli --help
```

The CLI supports contain, restore and history operations.

Containment and restoration require the exact identity
of the designated response test client.

Dry-run mode is the default. Actual execution requires
the --execute flag, operator label, reason and explicit
confirmation of the action and full container ID.

Review persistent response history:

```bash
python -m response.cli history
```

The response database is stored locally at:

    data/database/response.db

Runtime databases and lock files are excluded from Git.

The response mechanism requires an authorized Docker
administrator and is intended only for the designated
laboratory test client.

## Incident Reporting Validation

Two laboratory incident scenarios were validated on December 6, 2026.

| Scenario | Priority | Status | Investigations | Responses |
|---|---|---|---:|---:|
| SSH correlation | P2 | Resolved | 2 | 0 |
| Suricata test marker | P4 | New | 0 | 3 |

Both incidents were successfully exported in Markdown
and HTML formats.

Nine automated exporter security tests passed.

See the [report validation results](tests/SG-TEST-009-incident-reporting.md) for the SSH investigation and Suricata response. The report images are redacted lab samples.

### Reporting CLI

Activate the project Python environment and run:

```bash
python -m reporting.cli --fingerprint FINGERPRINT --format both
```

Replace FINGERPRINT with a valid stored alert fingerprint.

Supported formats:

- markdown
- html
- both

Reports are stored under data/reports/ with restricted
file permissions and are excluded from version control.

Response associations use manually supplied alert IDs
and do not independently establish attribution.

## Final End-to-End Integration Results

Final validation completed on December 8, 2026.

The monitored endpoint, Suricata sensor and Wazuh
collector were successfully deployed under the same
Docker Compose project.

A controlled HTTP test marker generated both network
and endpoint security alerts. The network alert was
investigated, associated with human-approved containment
and restoration actions, resolved and exported as
structured Markdown and HTML incident reports.

| Metric | Final observed result |
|---|---|
| Documented test suites | 12/12 passed |
| Defined regression checks | 168/168 passed |
| Total stored alerts | 394 |
| Unique alert fingerprints | 394 |
| Duplicate fingerprints | 0 |
| P1 alerts | 0 |
| P2 alerts | 2 |
| P3 alerts | 156 |
| P4 alerts | 236 |
| Resolved alerts | 2 |
| Investigation history records | 4 |
| Successful response audit records | 5 |
| Running containers | 7 |
| Active automation timers | 2 |
| Database integrity | OK |
| Foreign key violations | 0 |
| Screenshots included in this snapshot | 48 of 48 |
| Documented troubleshooting issues | 8 |

These statistics represent the final laboratory
measurement, not confirmed real-world security incidents.

### Final Security Overview

![Final security overview](evidence/08-final-integration/03-security-overview.png)

### Integrated Network and Endpoint Detection

![Correlated security alerts](evidence/08-final-integration/02-correlated-security-alerts.png)

### Resolved Investigation

![Resolved investigation](evidence/08-final-integration/06-resolved-investigation-history.png)

### Audited Incident Response

[View the approval, response and recovery checks](docs/lab-case-study.md#3-keep-containment-reversible).

The final containment and restoration execution intervals
were 258 milliseconds and 215 milliseconds respectively.

These are individual recorded laboratory observations,
not production performance guarantees.

See [SG-TEST-012 — Final Integration](tests/SG-TEST-012-final-integration.md)
for complete acceptance results, regression coverage,
resource measurements and known limitations.

## Project Structure

```text
SentinelGuard/
├── infrastructure/
├── endpoint/
├── detection/
│   ├── suricata/
│   └── collector/
├── automation/
├── dashboard/
├── response/
├── reporting/
├── tests/
├── docs/
│   └── troubleshooting/
├── evidence/
├── .gitignore
└── README.md
```

The automation directory contains the alert processing
engine and investigation management backend.

The dashboard directory contains the implemented SOC
visualization and investigation interface.

The response directory contains target validation,
operator approval, execution locking, controlled Docker
operations and persistent response auditing.

The reporting directory contains read-only incident
retrieval, structured report generation, Markdown and
HTML rendering, controlled file export and the reporting CLI.

Sensitive runtime data, authentication material, generated
configuration and raw logs are excluded from version control.

## Deployment and Demonstration

- [Installation and Deployment Guide](docs/installation.md)
- [Demonstration Guide](docs/demo-guide.md)
- [System Architecture](docs/architecture.md)
- [Alert Automation Architecture](docs/alert-automation.md)

The installation guide documents the validated laboratory
environment, deployment prerequisites, configuration,
operational procedures and recovery considerations.

The demonstration guide presents the integrated security
workflow from controlled detection through investigation,
human-approved response and incident reporting.

Complete fresh-install reproducibility remains unverified.

## Test Documentation

- [SG-TEST-001 — SSH Invalid User](tests/SG-TEST-001-ssh-invalid-user.md)
- [SG-TEST-002 — File Integrity Monitoring](tests/SG-TEST-002-file-integrity-monitoring.md)
- [SG-TEST-003 — Web Security Monitoring](tests/SG-TEST-003-web-security-monitoring.md)
- [SG-TEST-004 — SSH Correlation](tests/SG-TEST-004-ssh-correlation.md)
- [SG-TEST-005 — Network Detection](tests/SG-TEST-005-suricata-network-detection.md)
- [SG-TEST-006 — Alert Automation](tests/SG-TEST-006-alert-automation.md)
- [SG-TEST-007 — SOC Dashboard](tests/SG-TEST-007-soc-dashboard.md)
- [SG-TEST-008 — Incident Response](tests/SG-TEST-008-incident-response.md)
- [SG-TEST-009 — Incident Reporting](tests/SG-TEST-009-incident-reporting.md)
- [SG-TEST-010 — Endpoint Migration](tests/SG-TEST-010-endpoint-migration.md)
- [SG-TEST-011 — Endpoint Recovery](tests/SG-TEST-011-endpoint-recovery.md)
- [SG-TEST-012 — Final Integration](tests/SG-TEST-012-final-integration.md)

## Troubleshooting

- [SG-ISSUE-001 — Collector Build Failure](docs/troubleshooting/SG-ISSUE-001-collector-build-failure.md)
- [SG-ISSUE-002 — Compose YAML Error](docs/troubleshooting/SG-ISSUE-002-compose-yaml-error.md)
- [SG-ISSUE-003 — Endpoint Restart Failure](docs/troubleshooting/SG-ISSUE-003-endpoint-restart-failure.md)

- [SG-ISSUE-004 — Archive Extraction Failure](docs/troubleshooting/SG-ISSUE-004-archive-extraction-failure.md)
- [SG-ISSUE-005 — Empty Archive Handling](docs/troubleshooting/SG-ISSUE-005-empty-archive-handling.md)
- [SG-ISSUE-006 — Stale Export Prevention](docs/troubleshooting/SG-ISSUE-006-stale-export-prevention.md)
- [SG-ISSUE-007 — Dashboard Browser Compatibility](docs/troubleshooting/SG-ISSUE-007-dashboard-browser-compatibility.md)
- [SG-ISSUE-008 — Authentication Log Permissions](docs/troubleshooting/SG-ISSUE-008-auth-log-permissions.md)

## Development Roadmap

- [x] Infrastructure preparation and resource optimization
- [x] Monitored Linux endpoint deployment
- [x] SSH authentication monitoring
- [x] File integrity monitoring
- [x] Web security monitoring
- [x] SSH event correlation
- [x] Suricata network intrusion detection
- [x] Wazuh network log collector integration
- [x] Post-reboot detection regression
- [x] Persistent endpoint identity and v1.5 migration
- [x] Endpoint migration regression testing
- [x] Endpoint filesystem backup and integrity verification
- [x] Operational endpoint recovery validation
- [x] Unified Compose deployment in the existing laboratory
- [x] Encrypted external endpoint recovery backup verification
- [ ] Complete fresh-install reproducibility validation
- [x] Python alert normalization and structured processing
- [x] Rule-based alert prioritization engine
- [x] SQLite alert storage and deduplication
- [x] Scheduled live alert ingestion
- [x] Historical alert recovery
- [x] Automation integration and regression testing
- [x] Incident management and tracking
- [x] Streamlit incident dashboard
- [x] Human-approved incident containment
- [x] Reversible network restoration
- [x] Persistent response auditing
- [x] Response safety and regression verification
- [x] On-demand incident report generation
- [x] Markdown and HTML report export
- [x] Reporting security and regression verification
- [x] Final functional integration and regression validation
- [ ] Final repository security review
- [x] Complete installation and demonstration documentation

## Security Scope

All security simulations are restricted to authorized
laboratory environments.

No unauthorized external systems are targeted.

Suricata operates as a passive IDS. Controlled test
signatures do not perform actual vulnerability exploitation.

Authentication keys, credentials and sensitive runtime
data must never be committed to the public repository.

## Current Limitations

- Suricata uses host networking for packet capture.
- Sensor interface configuration warnings remain.
- Full clean infrastructure rebuild is not yet validated.
- Wazuh Manager network attachment is currently manual.
- Agent enrollment security requires further hardening.
- Read-only agent identity mounts require controlled credential rotation.
- Unified Compose deployment is validated within the existing laboratory.
- Endpoint recovery from a filesystem backup has been validated within the existing Wazuh environment.
- Encrypted external endpoint recovery backup is verified; complete infrastructure disaster recovery remains untested.
- The recovered endpoint's syscheckd process required forced termination during shutdown.
- Endpoint SSH host keys and historical local logs are not persisted across container recreation.
- Log rotation and long-duration testing remain pending.
- Response execution requires explicit operator approval.
- Containment is limited to the designated Docker test client.
- Automatic alert-triggered remediation is not implemented.
- Alert references are manually supplied and not validated.
- Response operator identities are self-reported.
- Direct Docker operations bypass response auditing.
- Rejected approvals are not persistently recorded.
- Response audit history is not tamper-proof.
- Execution locking protects cooperating CLI processes only.
- Dedicated pending and uncertain outcome reconciliation is absent.
- High-volume ingestion performance remains untested.
- Historical recovery uses a configured start date.
- Automation service paths are laboratory-specific.
- Extended recurring historical recovery remains untested.
- Classification does not incorporate asset criticality.
- Dashboard analyst identities are self-reported labels.
- Dashboard authentication and role-based access control are absent.
- Investigation history is not tamper-proof.
- Concurrent browser sessions remain incompletely tested.
- Dashboard alert loading has not been tested at enterprise scale.
- Firefox compatibility remains unresolved.
- Dashboard deployment requires an initialized database and investigation schema.
- Incident reports require manual CLI invocation.
- Reporting uses separate databases without a shared atomic snapshot.
- Response associations rely on manually supplied alert identifiers.
- Generated reports are not encrypted or digitally signed.
- Combined report exports are not atomic multi-file operations.
- Reporting edge cases are not exhaustively tested.

## Project Status

Functional implementation and regression validation complete.

Final release preparation is in progress.

Endpoint detection, network detection, automated alert
processing, SOC visualization, investigation management,
human-approved incident response and on-demand incident
reporting have been implemented and validated through
controlled laboratory testing.

Twelve documented test suites have passed their defined
acceptance criteria.

Endpoint migration to version 1.5 passed all eight
defined migration regression checks.

Endpoint backup and operational recovery passed all nine
defined recovery milestones, including authentication
identity preservation and successful security alert delivery.

The project has passed:

- 132 automated unit tests.
- 27 incident response verification checks.
- 9 reporting exporter security tests.

Combined total: 168 successful regression checks.

All 48 lab screenshots are included. Ten were cropped or redacted for privacy. Black bars conceal selected identifiers. [View the endpoint overview](evidence/02-endpoint-deployment/06-agent-overview.png).

Fresh-install reproducibility and complete disaster
recovery remain unverified.

Production security hardening remains outside the
validated laboratory scope.

Last integrated lab run on 8 December 2026.
