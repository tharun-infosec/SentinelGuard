# SentinelGuard — System Architecture

## 1. Overview

SentinelGuard is an open-source cybersecurity monitoring
and incident response laboratory designed to simulate
a small enterprise security operations environment.

The current implementation provides centralized endpoint
monitoring, network intrusion detection, security event
correlation, alert generation and threat investigation.

Automated alert processing, persistent storage and historical
recovery are implemented and validated.

The SOC dashboard and investigation management are
implemented and validated.

Human-approved incident containment, reversible network
restoration and persistent response auditing are
implemented and validated.

On-demand incident reporting is implemented and validated.

## 2. Infrastructure

- Host operating system: Windows 11
- Hypervisor: Oracle VirtualBox
- Laboratory operating system: Kali Linux
- Allocated memory: 8 GB
- Allocated processors: 4 vCPUs
- Container runtime: Docker Engine
- Container orchestration: Docker Compose
- Wazuh version: 4.14.10
- Suricata version: 8.0.8
- Monitored endpoint: Ubuntu 24.04 LTS
- Python version: 3.13.3
- SQLite version: 3.46.1
- Automation scheduling: systemd
- Streamlit version: 1.68.0
- Pandas version: 3.1.2
- Plotly version: 7.2.0
- Validated dashboard browser: Chromium
- SOC dashboard address: 127.0.0.1:8501

## 3. Network Architecture

### SentinelGuard Lab Network

- Name: sentinelguard-lab
- Driver: bridge
- Internal: true
- Subnet: 172.19.0.0/16
- Observed bridge: br-<lab-network-prefix>

| Component | Observed IP on December 4 |
|---|---|
| Wazuh Manager | 172.19.0.2 |
| SentinelGuard endpoint | 172.19.0.3 |
| Wazuh collector | 172.19.0.4 |

Temporary test clients join this network during
authorized detection tests.

Container IP addresses are dynamically assigned and
may change following restarts or recreation.

Agents communicate with the manager using the
wazuh-manager DNS alias rather than a fixed IP address.

### Dedicated Response Test Client

- Name: sentinelguard-response-client
- Network: sentinelguard-lab
- Observed IP on December 6: 172.19.0.5
- Runtime image: sentinelguard-endpoint:1.4
- Runtime user: 65534:65534
- Memory limit: 128 MiB
- CPU limit: 0.25 CPU
- Root filesystem: Read-only
- Linux capabilities: All dropped
- No-new-privileges: Enabled

The client is a disposable laboratory workload running
a sleep process rather than endpoint monitoring services.

It is the only authorized target of the controlled
incident response mechanism.

Container identity is validated using the full container
ID, expected name, role label and network configuration.

Containment disconnects the client from the laboratory
network without stopping or deleting the container.

Restoration reconnects the same container to the
validated laboratory network.

### Wazuh Backend Network

- Name: single-node_default
- Driver: bridge
- Internal: false
- Subnet: 172.18.0.0/16

Previously observed backend addresses:

| Component | Observed IP |
|---|---|
| Wazuh Dashboard | 172.18.0.2 |
| Wazuh Indexer | 172.18.0.3 |
| Wazuh Manager | 172.18.0.4 |

The Wazuh Manager is dual-homed, allowing it to receive
laboratory telemetry and communicate with backend services.

### Suricata Capture Architecture

Suricata uses host networking to passively inspect
traffic on the laboratory Docker bridge.

It does not join the internal network as an ordinary
bridge-network container.

The capture interface and HOME_NET subnet are discovered
dynamically and inserted into a configuration template.

## 4. Logical Architecture

```mermaid
flowchart TD
    subgraph LAB["SentinelGuard Internal Network"]
        T["Authorized Test Client"]
        E["Ubuntu Endpoint"]
        L["SSH and Nginx Logs"]
        F["File Integrity Monitoring"]
        A["Wazuh Agent 002"]
        C["Wazuh Collector 003"]
        T --> E
        E --> L
        E --> F
        L --> A
        F --> A
    end

    subgraph HOST["Kali VM Host Network"]
        S["Suricata AF_PACKET Sensor"]
        J["Shared EVE JSON Log Directory"]
        S --> J
    end

    M["Wazuh Manager - Dual-homed"]

    subgraph BACKEND["Wazuh Backend Network"]
        I["Wazuh Indexer"]
        D["Wazuh Dashboard"]
    end

    T -. Lab traffic observation .-> S
    J -->|"Read-only log mount"| C
    A -->|"TCP 1514"| M
    C -->|"TCP 1514"| M
    M -->|"Alert forwarding"| I
    D -->|"Search and visualization"| I
    D -->|"Management API"| M

    subgraph AUTOMATION["Kali Host Automation"]
        X["Privileged Live Exporter"]
        R["Privileged Historical Exporter"]
        P["Unprivileged Python Ingestion"]
        DB["SQLite Alert Database"]

        X --> P
        R --> P
        P --> DB
    end

    M -->|"Current alerts"| X
    M -->|"Historical archives"| R
        subgraph SOC["Local SOC Dashboard"]
        UI["Streamlit Dashboard"]
        RO["Read-only Database Access"]
        INV["Investigation Management"]
        UI --> RO
        UI --> INV
    end

    RO -->|"Read alerts and history"| DB
    INV -->|"Transactional status and history updates"| DB
        subgraph RESPONSE["Controlled Incident Response"]
        OP["Human Operator"]
        CLI["Response CLI"]
        POLICY["Target Policy and Execution Lock"]
        SERVICE["Response Orchestration"]
        AUDIT["SQLite Response Audit"]
        EXEC["Docker Executor"]

        OP --> CLI
        CLI --> POLICY
        POLICY --> SERVICE
        SERVICE -->|"Pending request"| AUDIT
        SERVICE --> EXEC
        EXEC -->|"Verified outcome"| SERVICE
        SERVICE -->|"Final audit outcome"| AUDIT
    end

    RC["Dedicated Response Test Client"]
    UI -. Manual alert review .-> OP
    EXEC -->|"Disconnect or reconnect"| RC
    subgraph REPORTING["Incident Reporting"]
        RCLI["Reporting CLI"]
        RDATA["Read-only Incident Retrieval"]
        RGEN["Structured Report Generator"]
        RRENDER["Markdown and HTML Renderers"]
        REXPORT["Controlled File Export"]
        RFILES["Private Report Files"]

        RCLI --> RDATA
        RDATA --> RGEN
        RGEN --> RRENDER
        RRENDER --> REXPORT
        REXPORT --> RFILES
    end

    OP -->|"Manual report request"| RCLI
    RDATA -->|"Read alerts and investigations"| DB
    RDATA -->|"Read associated responses"| AUDIT
```

The diagram represents logical telemetry flow.
Suricata observes traffic without forwarding or blocking
the original network packets.

## 5. Component Responsibilities

### Monitored Endpoint

Runs OpenSSH, Nginx, rsyslog and the Wazuh Agent.

Generates authentication logs, web access logs and
file integrity events.

### Wazuh Endpoint Agent

- Agent ID: 002
- Name: sentinelguard-endpoint

Collects endpoint telemetry and forwards events to
the Wazuh Manager.

### Suricata Sensor

- Version: 8.0.8
- Capture method: AF_PACKET
- Mode: Passive IDS

Inspects laboratory network traffic and generates
structured EVE JSON events.

The current custom signature detects a controlled
HTTP test marker using signature ID 1000001.

### Wazuh Network Log Collector

- Agent ID: 003
- Name: sentinelguard-collector

Reads Suricata EVE JSON events through a read-only
shared log directory.

Forwards network security telemetry to the manager.

Endpoint-specific monitoring modules are intentionally
disabled in the dedicated collector.

### Wazuh Manager

Receives, decodes and analyzes security events.

Applies detection rules and event correlation to
generate security alerts.

Built-in rule 86601 generates alerts for the tested
Suricata JSON detection events.

### Wazuh Indexer

Indexes and stores security alerts for searching
and investigation.

### Wazuh Dashboard

Provides security monitoring, threat hunting,
alert investigation and visualization.

### Alert Exporters

Privileged Bash services retrieve current and historical
Wazuh alerts through Docker exec.

Validated JSONL exports are published atomically.

### Python Automation Engine

Normalizes security alerts, assigns rule-based priorities
and generates investigation recommendations.

Ingestion runs under the unprivileged Kali user.

### SQLite Database

Stores normalized alerts, classification results and
investigation statuses.

SHA-256 fingerprints prevent duplicate alert insertion.

### SentinelGuard SOC Dashboard

Provides a local security operations interface using
Streamlit, Pandas and Plotly.

Implemented capabilities include:

- Security alert metrics and visualizations.
- Priority and category distribution.
- Historical alert timelines.
- Multi-category filtering and literal search.
- Detailed alert investigation.
- Controlled investigation status management.
- Persistent investigation history.

The dashboard listens on 127.0.0.1:8501.

Monitoring operations use a read-only SQLite connection
with query-only protection.

### Investigation Management Backend

The investigation backend validates analyst labels,
investigation notes, alert fingerprints and status changes.

Supported statuses:

- new
- investigating
- resolved
- false_positive

Status updates and investigation history insertion
occur within a single database transaction.

Failed audit insertion causes the transaction to roll back.

Expected-status validation rejects stale updates when
the current database status differs from the supplied
expected status.

Investigation history is stored in the
investigation_history table.

Each history record contains:

- Alert fingerprint.
- Previous status.
- New status.
- Analyst label.
- Investigation notes.
- UTC timestamp.

Analyst labels are self-reported and are not authenticated
user identities.

The investigation history is not a tamper-proof audit log.

### Controlled Incident Response Backend

The response backend is implemented as a separate
Python command-line application.

| Component | Responsibility |
|---|---|
| policy.py | Target and network validation |
| audit.py | Persistent response request and outcome storage |
| audit_schema.sql | Response audit database schema |
| executor.py | Restricted Docker operations and verification |
| service.py | Response orchestration and unresolved request checks |
| locking.py | Exclusive execution locking |
| cli.py | Operator interaction and explicit approval |

The CLI defaults to dry-run mode.

Actual execution requires an operator label, reason,
explicit execution flag and confirmation containing
the requested action and full container ID.

The application runs as an unprivileged Python process
and invokes authorized Docker commands through sudo.

The dashboard does not execute response commands.

### Response Audit Database

Response history is stored separately from the
alert and investigation database.

Runtime database:

    data/database/response.db

Execution lock:

    data/database/response.lock

Both files have restricted permissions and are
excluded from version control.

Supported response statuses:

- pending
- succeeded
- failed
- uncertain

A pending audit record is committed before the
Docker network operation is attempted.

The service verifies the resulting network membership
before finalizing the response outcome.

Pending or uncertain records prevent further response
execution until the situation is reviewed.

The database records operator labels, reasons,
container and network identities, optional alert
references, outcomes and UTC timestamps.

Alert references are manually supplied and do not
establish automatic attribution or authorization.

### Incident Reporting Engine

The reporting engine generates structured incident reports
from stored security alerts, investigation history and
associated response records.

| Module | Responsibility |
|---|---|
| reporting/data_access.py | Read-only incident retrieval |
| reporting/generator.py | Structured report construction |
| reporting/renderers.py | Markdown and HTML rendering |
| reporting/exporter.py | Controlled file export |
| reporting/cli.py | Operator-invoked reporting interface |

The reporting workflow is:

1. Accept a valid alert fingerprint.
2. Retrieve the corresponding security alert.
3. Retrieve associated investigation history.
4. Retrieve response records using the alert identifier.
5. Construct a structured nine-section report.
6. Render the selected output format.
7. Export the report to private runtime storage.

Both database connections use SQLite read-only mode
and query-only enforcement.

Response associations are suppressed when the alert
identifier is ambiguous.

Manually supplied response references do not establish
independent attribution.

### Report Storage and Export Controls

Runtime report directory:

    data/reports/

The output directory requires permission mode 0700.

Generated report files use permission mode 0600.

The exporter uses unique filenames, exclusive file
creation and final-component symbolic link protection.

Handled write failures trigger incomplete file cleanup.

HTML reports use escaped dynamic content, embedded
styles and a restrictive Content Security Policy.

Markdown rendering includes targeted escaping safeguards.

Generated reports are excluded from version control.

The reporting engine does not require privileged Docker
access and does not execute incident response operations.

Report generation is initiated manually through the CLI.

### Systemd Automation

Schedules live export approximately fifteen seconds
after the previous exporter completes.

Historical recovery is scheduled approximately thirty
minutes after the previous recovery exporter completes.

Successful exports trigger their respective ingestion
services through OnSuccess.

For detailed implementation, see
[Alert Automation Architecture](alert-automation.md).

## 6. Communication Ports

| Port | Protocol | Purpose | VM Published |
|---|---|---|---|
| 443 | TCP | Dashboard HTTPS | Yes |
| 1514 | TCP | Agent communication | Yes |
| 1515 | TCP | Agent enrollment | Yes |
| 514 | UDP | Syslog ingestion | Yes |
| 55000 | TCP | Wazuh API | Yes |
| 9200 | TCP | Indexer API | Yes |
| 1516 | TCP | Manager clustering | No |
| 22 | TCP | Endpoint SSH | No |
| 80 | TCP | Endpoint HTTP | No |
| 8501 | TCP | Local SentinelGuard SOC dashboard | No (loopback listener) |

The SentinelGuard SOC dashboard runs directly on the
Kali host and is bound to 127.0.0.1.

Port 8501 is not published through Docker.
Dashboard port 443 maps to container port 5601.

Suricata does not require a published application port
for passive packet capture.

## 7. Resource Allocation

| Component | Memory limit | CPU limit |
|---|---|---|
| Monitored endpoint | 512 MiB | 1.0 CPU |
| Suricata sensor | 768 MiB | 1.0 CPU |
| Wazuh collector | 256 MiB | 0.5 CPU |
| Dedicated response client | 128 MiB | 0.25 CPU |

These limits apply to the SentinelGuard laboratory
containers.

The Wazuh backend uses its existing single-node
deployment configuration.

## 8. Configuration and Deployment

### Network Discovery

infrastructure/discover-network.sh validates the
laboratory network and discovers its bridge and subnet.

### Configuration Generation

infrastructure/generate-suricata-config.sh generates
a machine-specific Suricata configuration from the
portable configuration template.

Template:

    detection/suricata/config/suricata.yaml.template

Generated runtime configuration:

    data/generated/suricata.yaml

The generated configuration is excluded from Git.

### Docker Compose

infrastructure/docker-compose.yml defines the endpoint,
Suricata sensor and Wazuh collector services.

All three services are now Compose-managed containers.

The endpoint has been migrated to image version 1.5
with persistent authentication identity and corrected
authentication log permissions.

The endpoint, sensor and collector now belong to the
unified Compose project infrastructure.

The original v1.3 endpoint container was removed after
verified backup and operational recovery testing.

The preserved v1.5 endpoint and recovery validation
containers remain stopped.

Containers sharing the same Wazuh authentication
identity must never run simultaneously.

All eight endpoint migration regression checks passed.

Unified Compose deployment passed final integration
validation within the existing laboratory.

Complete clean installation validation remains pending.

## 9. Runtime Data and Identity Persistence

Suricata writes runtime logs to:

    data/suricata/

The collector mounts this directory read-only.

The collector authentication identity is persisted
through a read-only bind mount.

Protected backup:

    data/identities/collector/client.keys

Runtime identity:

    data/runtime/collector/client.keys

The authentication identity was preserved across
Compose migration and VM restart.

Both files are excluded from version control.

The endpoint authentication identity is now persisted
through a read-only bind mount.

Protected backup:

    data/identities/endpoint/client.keys

Runtime identity:

    data/runtime/endpoint/client.keys

The runtime identity is mounted at:

    /var/ossec/etc/client.keys

The endpoint retained agent ID 002 across container
recreation and restart.

The runtime identity uses UID 102, GID 103 and
file permissions 0640.

The protected backup uses root ownership and
file permissions 0600.

Both files are excluded from version control.

Credential rotation and re-enrollment require a
controlled maintenance procedure.

SSH host keys and historical endpoint logs are not
persisted across container recreation.

See [SG-TEST-010](../tests/SG-TEST-010-endpoint-migration.md)
for migration and regression verification.

Authentication material must never be published.

### Automation Runtime Data

Current alert export:

    /var/lib/sentinelguard/exports/wazuh-current.jsonl

Historical alert export:

    /var/lib/sentinelguard/recovery/wazuh-archives.jsonl

Persistent alert database:

    data/database/sentinelguard.db

Export directories restrict unprivileged write access.

Runtime databases and exported raw alerts must not be
included in the public repository.

## 10. Implemented Security Controls

- Internal Docker network for endpoint and collector.
- Separation of laboratory and backend services.
- No published endpoint SSH or HTTP ports.
- SHA-256 verification of downloaded security packages.
- Restricted Docker build contexts.
- Runtime generation of SSH host keys.
- Restricted agent configuration permissions.
- Non-privileged Suricata container.
- All default Suricata capabilities dropped.
- Explicit CAP_NET_RAW capability for packet capture.
- No-new-privileges for sensor and collector.
- Read-only sensor configuration and rule mounts.
- Read-only collector log and authentication mounts.
- Git credential and runtime data exclusions.
- Git author and committer email privacy.
- Screenshot privacy review.
- Privileged export and unprivileged ingestion separation.
- Restricted systemd service environments.
- Exporter locking and execution time limits.
- Export size limits and JSONL validation.
- Atomic export publication.
- Preservation of previous valid exports on failure.
- Parameterized SQL and transactional ingestion.
- Database constraints and fingerprint deduplication.
- Loopback-only SOC dashboard binding.
- Streamlit CORS and XSRF protection enabled.
- Streamlit usage statistics disabled.
- Read-only SQLite monitoring connections.
- Separate controlled investigation write operations.
- Mandatory analyst labels and investigation notes.
- Expected-status validation for investigation updates.
- Atomic status updates and history insertion.
- Investigation history foreign key constraints.
- Dedicated non-root response test client.
- Read-only response client root filesystem.
- All response client Linux capabilities dropped.
- Exact container and network identity validation.
- Protected infrastructure target rejection.
- Dry-run response execution by default.
- Explicit human approval for network changes.
- Exclusive response CLI execution locking.
- Persistent pending request recording before execution.
- Post-execution network membership verification.
- Unresolved response request execution blocking.
- Restricted response database and lock permissions.
- Separation of dashboard and privileged response operations.

## 11. Validated Detection Capabilities

| Test suite | Capability | Result |
|---|---|---|
| SG-TEST-001 | SSH invalid-user detection | PASS |
| SG-TEST-002 | File integrity monitoring | PASS |
| SG-TEST-003 | Web security monitoring | PASS |
| SG-TEST-004 | SSH event correlation | PASS |
| SG-TEST-005 | Network detection and SIEM integration | PASS |
| SG-TEST-006 | Alert automation and historical recovery | PASS |
| SG-TEST-007 | SOC dashboard and investigation management | PASS |
| SG-TEST-008 | Controlled incident response | PASS |
| SG-TEST-009 | Structured incident reporting | PASS |
| SG-TEST-010 | Endpoint migration and regression | PASS |
| SG-TEST-011 | Endpoint backup and recovery | PASS |
| SG-TEST-012 | Final end-to-end integration | PASS |

Validated scenarios include:

- SSH invalid-user authentication events.
- Repeated SSH authentication event correlation.
- File creation, modification and deletion.
- HTTP 404 event detection.
- SQL injection signature detection.
- Cross-site scripting signature detection.
- Repeated web error correlation.
- Custom Suricata HTTP signature detection.
- Suricata-to-Wazuh alert forwarding.
- Benign HTTP traffic discrimination.
- Post-Compose detection regression.
- Post-reboot detection regression.
- Automated alert normalization and classification.
- Persistent storage and duplicate prevention.
- Historical JSON and gzip archive recovery.
- Investigation status preservation.
- Combined live and historical scheduled ingestion.
- Controlled database lock recovery.
- End-to-end automatic alert ingestion.
- Security alert visualization and filtering.
- Controlled investigation status transitions.
- Persistent investigation history.
- Atomic rollback on investigation audit failure.
- Read-only monitoring connection enforcement.
- Investigation history preservation during duplicate replay.
- Dry-run response validation.
- Incorrect operator confirmation rejection.
- Protected infrastructure target rejection.
- Human-approved network containment.
- Reversible network restoration.
- Persistent response auditing.
- Concurrent execution lock verification.
- Pending and uncertain request execution blocking.
- Post-response infrastructure availability verification.

Signature detection does not establish successful
exploitation or confirmed compromise.

## 12. Recovery and Reliability

### Endpoint Backup and Operational Recovery

The original endpoint filesystem and container runtime
metadata were preserved in a protected local backup.

All five recovery files passed SHA-256 verification.

The exported filesystem was successfully imported as
a private recovery image.

Isolated filesystem validation confirmed the presence
of essential configurations, executables and the
original authentication identity.

The recovered endpoint successfully started within
the existing internal laboratory network.

Wazuh agent ID 002 was preserved without duplicate
agent registration.

Normal HTTP requests returned status 200.

A controlled HTTP 404 event generated Wazuh rule 31101,
confirming functional security alert delivery.

The recovered container exited with code 0 after
30.38 seconds, although the Wazuh syscheckd process
required forced termination.

All nine defined recovery milestones passed.

Recovery archives and imported recovery images contain
sensitive authentication material and must remain private.

The encrypted endpoint recovery archive was transferred
outside the VM and verified using SHA-256 checksums
on December 8, 2026.

Complete infrastructure disaster recovery remains untested.

See [SG-TEST-011](../tests/SG-TEST-011-endpoint-recovery.md)
for detailed recovery verification and limitations.

### VM Restart Recovery

The infrastructure was successfully restored
following a complete VM restart.

Recovery verified:

- Wazuh backend service availability.
- Endpoint startup repair.
- Suricata packet capture.
- Historical Suricata log preservation.
- Collector identity preservation.
- Agent 002 and Agent 003 connectivity.
- Positive and negative detection regression.
- Wazuh Dashboard alert visualization.

Endpoint startup troubleshooting is documented in:

[SG-ISSUE-003](troubleshooting/SG-ISSUE-003-endpoint-restart-failure.md)

### Automation Recovery Verification

Historical recovery automatically recovered two agent
shutdown alerts missed during the previous shutdown.

The live and historical pipelines operated successfully
during combined scheduled testing.

Final validation on December 6, 2026:

| Metric | Result |
|---|---|
| Python unit tests | 83/83 passed |
| Stored alerts | 353 |
| Unique fingerprints | 353 |
| Historical archive coverage | 346/346 (100%) |
| Database integrity | OK |
| Foreign key violations | 0 |

A controlled network detection event reached database
insertion approximately 8.829 seconds after Suricata
detection.

This represents an individual laboratory observation,
not a production performance guarantee.

See [SG-TEST-006](../tests/SG-TEST-006-alert-automation.md)
for detailed test results and evidence.

### SOC Dashboard and Investigation Verification

Final validation on December 6, 2026:

| Metric | Result |
|---|---|
| Stored alerts | 353 |
| New alerts | 352 |
| Resolved alerts | 1 |
| Investigation history records | 2 |
| Historical replay duplicates skipped | 346 |
| Dashboard and investigation tests | 49/49 passed |
| Complete automated regression suite | 132/132 passed |
| Database integrity | OK |
| Foreign key violations | 0 |

The investigation lifecycle was validated using
a controlled SSH correlation alert.

Duplicate historical ingestion preserved the
resolved status and investigation history.

Isolated replay testing preserved the logical
database checksum.

The operational database checksum remained unchanged
during subsequent automated testing.

See [SG-TEST-007](../tests/SG-TEST-007-soc-dashboard.md)
for detailed verification results and evidence.

Browser compatibility troubleshooting is documented in
[SG-ISSUE-007](troubleshooting/SG-ISSUE-007-dashboard-browser-compatibility.md).

### Controlled Incident Response Verification

Validation completed on December 6, 2026.

| Metric | Result |
|---|---|
| Successful containment records | 2 |
| Successful restoration records | 1 |
| Unresolved response records | 0 |
| Contained client connectivity | HTTP 000, curl exit 7 |
| Restored client connectivity | HTTP 200 |
| Response database integrity | OK |
| Running containers after testing | 7 |
| Active SentinelGuard agents | 2 |
| Response-specific verification checks | 27/27 passed |
| Existing automated unit tests | 132/132 passed |
| Combined verification checks | 159/159 passed |

Observed response execution durations:

- First containment: 270 ms
- Second containment: 239 ms
- Audited restoration: 228 ms
- Average recorded duration: 245.7 ms

These durations measure the interval between persistent
request recording and outcome finalization.

The first containment was followed by manual restoration
outside the application audit boundary.

A subsequent complete containment and restoration cycle
was successfully performed through the audited CLI.

All original response records were preserved.

If a response outcome is uncertain, further execution
must stop while the operator reviews actual network
state and persistent audit history.

Manual recovery must be separately documented.
Unresolved records must not be blindly deleted.

See [SG-TEST-008](../tests/SG-TEST-008-incident-response.md)
for detailed acceptance tests, evidence and recovery guidance.

### Incident Reporting Verification

Validation completed on December 6, 2026.

| Metric | Result |
|---|---|
| Validated incident scenarios | 2 |
| Report sections per incident | 9 |
| Supported report formats | Markdown and HTML |
| Read-only database checks | 2/2 passed |
| Targeted rendering checks | 4/4 passed |
| Exporter security tests | 9/9 passed |
| Reporting evidence screenshots | 2 |
| Existing automated unit tests | 132/132 passed |
| Incident response verification checks | 27/27 passed |
| Combined automated regression checks | 168/168 passed |

The SSH correlation report included two investigation
records and no associated response records.

The Suricata test marker report included three associated
response records and no investigation records.

Both reports were successfully rendered and visually
inspected in Chromium.

Database integrity verification confirmed:

- 355 stored security alerts.
- Two investigation history records.
- Three successful response history records.
- No alert database foreign key violations.
- Successful integrity checks for both databases.

See [SG-TEST-009](../tests/SG-TEST-009-incident-reporting.md)
for detailed reporting verification and limitations.

### Final End-to-End Integration Verification

Validation completed on December 8, 2026.

The endpoint, Suricata sensor and Wazuh collector
were successfully deployed under the unified
infrastructure Compose project.

The existing endpoint and collector authentication
identities were preserved.

A controlled HTTP test marker generated both
Suricata network detection and endpoint web alerts.

The final operational workflow was verified:

1. Controlled security event generation.
2. Endpoint and network telemetry collection.
3. Centralized Wazuh alert generation.
4. Scheduled alert export and ingestion.
5. Python normalization and classification.
6. Persistent SQLite alert storage.
7. Dashboard filtering and analyst investigation.
8. Human-approved response target containment.
9. Audited network restoration.
10. Investigation closure.
11. Structured incident report generation.

| Metric | Final observed result |
|---|---|
| Documented test suites | 12/12 passed |
| Defined regression checks | 168/168 passed |
| Stored alerts | 394 |
| Unique fingerprints | 394 |
| Duplicate fingerprints | 0 |
| Resolved alerts | 2 |
| Investigation history records | 4 |
| Successful response audit records | 5 |
| Running containers | 7 |
| Active automation timers | 2 |
| Database integrity | OK |
| Foreign key violations | 0 |

The final containment operation disconnected only
the designated response test client.

The collector retained connectivity to the monitored
endpoint during containment.

Restoration reconnected the same response client
and restored HTTP 200 connectivity.

The selected network detection alert was resolved
and exported in both Markdown and HTML formats.

The generated report included two investigation
records and two associated response audit records.

### Final Resource Observation

The four custom laboratory containers consumed
approximately 107.85 MiB of combined memory at
the final measurement.

The Kali VM reported 2.8 GiB of available RAM and
approximately 23 GiB of available disk space.

These measurements are individual observations,
not sustained performance benchmarks.

### Final Validation Boundaries

The final integration validates functional operation
within the existing laboratory infrastructure.

It does not establish production readiness,
comprehensive detection coverage, complete disaster
recovery or fresh-install reproducibility.

Authenticated indexer cluster health was not
independently revalidated during the final stage.

See [SG-TEST-012](../tests/SG-TEST-012-final-integration.md)
for detailed acceptance criteria, runtime measurements,
regression results and evidence.

## 13. Current Limitations

- Backend ports are published on wildcard VM addresses.
- Manager attachment to the lab network is manual.
- Agent enrollment security requires further hardening.
- Unified Compose deployment is validated within the existing laboratory.
- Endpoint filesystem recovery is validated within the existing Wazuh environment.
- Complete infrastructure disaster recovery remains untested.
- External endpoint recovery backup is verified but does not cover the complete infrastructure.
- Recovered endpoint shutdown required forced termination of syscheckd.
- Endpoint authentication key rotation requires maintenance.
- Endpoint SSH host keys and local logs are not persisted across recreation.
- Containers share the underlying Linux kernel.
- Suricata host networking broadens network access.
- Suricata interface configuration warnings remain.
- Packet capture accuracy has not been comprehensively tested.
- Collector authentication key rotation requires maintenance.
- Runtime log rotation requires implementation.
- Full clean infrastructure rebuild remains unverified.
- Long-duration performance testing remains pending.
- High-volume ingestion performance remains untested.
- Sustained database write contention remains untested.
- Historical recovery uses a configured start date.
- Automation service paths and identities are lab-specific.
- Root-level Docker access remains a privileged boundary.
- Successful export does not guarantee downstream ingestion.
- Extended historical timer operation remains untested.
- Active log extraction is not an atomic source snapshot.
- Classification does not incorporate asset criticality.
- Local project commits require an external backup.
- Network isolation is not equivalent to complete
  infrastructure isolation.
- Dashboard authentication and RBAC are not implemented.
- Analyst identities are self-reported labels.
- Investigation history is not tamper-proof.
- Concurrent browser sessions remain incompletely tested.
- Dashboard alert loading is not optimized for enterprise scale.
- Firefox compatibility remains unresolved.
- Investigation schema initialization is a deployment prerequisite.
- Repeated schema initialization may cause unnecessary database writes.
- Response containment is restricted to one designated test client.
- Response operator identities are self-reported.
- Alert references are not automatically validated.
- Automatic alert-triggered remediation is not implemented.
- Rejected operator approvals are not persistently audited.
- Direct Docker operations bypass application safeguards.
- Response locking protects cooperating CLI processes only.
- Docker inspection and execution are not atomic.
- Response audit records are not tamper-proof.
- Dedicated unresolved outcome reconciliation is absent.
- Response client deployment is currently manual.
- Report generation requires manual CLI invocation.
- Reporting databases do not share an atomic snapshot.
- Report associations depend on manually supplied alert IDs.
- Generated reports are not encrypted or digitally signed.
- Combined report exports are not atomic multi-file operations.
- Abrupt process termination may leave incomplete report files.
- Filesystem safeguards do not cover every ancestor path manipulation.
- Reporting data-access edge cases remain incompletely tested.

## 14. Planned Architecture Extensions

- Additional contextual alert enrichment.
- Dedicated response outcome reconciliation.
- Validated alert-to-response references.
- Reproducible response client deployment.
- Scheduled incident reporting and notification workflows.
- Complete fresh-install and disaster recovery validation.

These extensions are planned and are not part of the
currently validated detection and automation layers.

## 15. Authorized Testing Scope

All security testing is restricted to the controlled
SentinelGuard laboratory environment.

No unauthorized external systems are targeted.

Suricata operates as a passive IDS, and the current
custom signature detects a harmless HTTP test marker.

## 16. Architecture Verification

Last updated: December 8, 2026.

Runtime topology and component behavior were verified
using Docker inspection, network discovery, process
status checks, controlled HTTP requests, security
event analysis and Wazuh Dashboard investigation.

Reporting behavior was verified through read-only database
access, structured report generation, browser inspection,
controlled export failure tests and automated regression
testing.

This document distinguishes implemented components,
observed behavior, known limitations and planned work.
