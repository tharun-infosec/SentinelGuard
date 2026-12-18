# SentinelGuard — Alert Automation Architecture

## 1. Overview

The SentinelGuard automation engine converts Wazuh security alerts into normalized, classified and persistent security records for SOC investigation.

The implementation uses Python, SQLite, Bash and systemd without requiring paid APIs or external cloud services.

## 2. Processing Pipeline

```mermaid
flowchart TD
    A[Wazuh Manager] --> B[Current Alert Exporter]
    A --> C[Historical Archive Exporter]
    B --> D[Live JSONL Export]
    C --> E[Historical JSONL Export]
    D --> F[Python Ingestion Engine]
    E --> F
    F --> G[Alert Normalization]
    G --> H[Priority Classification]
    H --> I[SQLite Database]
```

## 3. Automation Components

| Component | Responsibility |
|---|---|
| normalizer.py | Extract and validate structured alert fields |
| classifier.py | Assign event categories, priorities and recommendations |
| database.py | Manage database connections and persistent alert storage |
| schema.sql | Define database structure, constraints and indexes |
| ingest.py | Process JSONL records and manage ingestion transactions |
| validate_alerts.py | Validate alert normalization |
| validate_classification.py | Validate classification results |
| export-wazuh-alerts.sh | Export current Wazuh alerts |
| export-wazuh-archives.sh | Recover historical Wazuh alerts |
| test-export-failure.sh | Validate exporter failure handling |

## 4. Alert Normalization

The normalization module converts different Wazuh alert structures into a consistent representation.

Normalized fields include alert identifiers, timestamps, rule information, agent information, source and destination IP addresses, decoder information, MITRE ATT&CK identifiers and signature identifiers.

Timestamps are standardized to UTC.

A SHA-256 fingerprint derived from the manager name, alert ID and normalized timestamp provides a stable deduplication key.

## 5. Priority Classification

Classification policy version: 1.0.0.

| Priority | Severity | Default Wazuh level |
|---|---|---|
| P1 | Critical | 12–16 |
| P2 | High | 8–11 |
| P3 | Medium | 5–7 |
| P4 | Low | 0–4 |

Specific detection rules may enforce minimum priorities.

The classification engine also provides event categories, event types, classification reasons and recommended investigation actions.

Supported categories include:

- Authentication
- Web security
- File integrity
- Network detection
- Security configuration
- Infrastructure
- Uncategorized fallback

Classification is rule-based and does not use machine learning.

## 6. Persistent Storage

SQLite provides lightweight local storage without requiring a separate database server.

Database location:

`data/database/sentinelguard.db`

The database uses:

- Unique alert fingerprints.
- Parameterized SQL statements.
- Transaction-based ingestion.
- Database constraints.
- Query indexes.
- A ten-second busy timeout.
- Duplicate-safe insertion.

Supported investigation statuses are new, investigating, resolved and false_positive.

Repeated ingestion preserves existing investigation statuses.

## 7. Live Automation

The live exporter retrieves the current Wazuh alerts.json file and publishes a validated JSONL export.

The live timer first triggers approximately five seconds after activation and schedules subsequent executions approximately fifteen seconds after the previous exporter completes.

Successful exports trigger the unprivileged ingestion service through systemd OnSuccess.

## 8. Historical Recovery

The historical exporter processes eligible completed Wazuh alert archives beginning on December 3, 2026.

Both uncompressed JSON and gzip-compressed JSON archives are supported.

The historical timer first triggers approximately thirty seconds after activation and schedules subsequent executions approximately thirty minutes after the previous exporter completes.

Historical ingestion recovers missed records without duplicating previously stored alerts.

## 9. Security Controls

The export services require privileged Docker access, while ingestion runs under the unprivileged Kali user.

Implemented controls include:

- Separation of privileged export and unprivileged ingestion.
- Restricted export directory permissions.
- Atomic export publication.
- Temporary file cleanup.
- Exporter locking.
- Export size and execution time limits.
- JSONL validation before publication.
- Restricted systemd service environments.
- Read-only database verification.
- Exclusion of runtime databases, credentials and raw logs from Git.

Failed exports preserve the previous valid export.

Empty live exports and lock contention return non-success statuses to prevent unintended ingestion of stale exports.

## 10. Validation Results

Validation completed on December 6, 2026.

| Metric | Result |
|---|---|
| Python unit tests | 83 passed |
| Stored alerts | 353 |
| Unique fingerprints | 353 |
| Historical archive records | 346 |
| Historical records recovered or matched | 346 |
| Historical coverage | 100% |
| Database integrity | OK |
| Foreign key violations | 0 |

The live and historical pipelines successfully operated together.

Two previously missed agent shutdown alerts were automatically recovered from historical archives.

A controlled database lock test also verified successful ingestion after a temporary write lock was released.

## 11. Measured Detection Latency

A benign HTTP test marker generated both a Suricata network alert and a Wazuh web security alert.

| Measurement | Observed latency |
|---|---|
| Suricata to Wazuh | 0.761 seconds |
| Wazuh IDS alert to database insertion | 8.068 seconds |
| Suricata to database insertion | 8.829 seconds |
| Wazuh web alert to database insertion | 7.307 seconds |

These measurements represent individual controlled laboratory events, not guaranteed production performance.

Database insertion timestamps are not exact transaction commit timestamps.

## 12. Known Limitations

- The automation engine is designed for a small laboratory environment.
- High-volume ingestion and sustained database contention have not been benchmarked.
- Every possible log rotation race condition has not been tested.
- Exporting the active Wazuh log does not provide an atomic snapshot of the source file.
- The historical recovery start date is currently configured in the exporter.
- Systemd service paths and user identities are specific to the current laboratory deployment.
- Classification does not currently incorporate asset criticality or external threat intelligence.
- Root-level Docker access remains a privileged security boundary.
- Successful exporter execution does not guarantee successful downstream ingestion.
- Extended recurring historical timer operation has not been tested.
- Dashboard and incident response functionality are separate implementation phases.

## 13. Conclusion

The SentinelGuard automation engine successfully demonstrates structured security alert processing, priority classification, persistent storage, duplicate prevention, scheduled ingestion and historical alert recovery within a controlled cybersecurity laboratory.
