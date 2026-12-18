# SG-TEST-006 — Alert Automation and Historical Recovery

## 1. Test Information

| Field | Value |
|---|---|
| Test ID | SG-TEST-006 |
| Project | SentinelGuard |
| Test dates | December 4–6, 2026 |
| Environment | Isolated cybersecurity laboratory |
| Overall result | PASS for defined test cases |

## 2. Objective

Validate automated security alert normalization, classification, persistent storage, duplicate prevention, historical recovery and scheduled ingestion.

## 3. Tools and Components

- Wazuh 4.14.10
- Suricata 8.0.8
- Python 3.13.3
- SQLite 3.46.1
- Bash
- systemd
- Docker
- Python unittest

## 4. Unit Testing

| Module | Tests passed |
|---|---:|
| Normalizer | 21 |
| Classifier | 21 |
| Database | 23 |
| Ingestion | 18 |
| Total | 83 |

Final regression execution time: 0.072 seconds.

All unit tests passed.

## 5. Historical Ingestion

The initial Wazuh alert dataset contained 340 records.

All 340 records were successfully normalized, classified and inserted into SQLite.

Replaying the same dataset produced 340 duplicate records and no additional database entries.

Result: PASS.

## 6. Historical Archive Recovery

An isolated recovery database was used to validate recovery from historical archives.

The test processed 22 current alerts and 322 historical alerts.

| Metric | Result |
|---|---:|
| Current alerts | 22 |
| Historical alerts | 322 |
| Recovered database records | 344 |
| Unique fingerprints | 344 |
| Historical replay duplicates | 322 |

The recovered fingerprint set matched the production laboratory database.

Result: PASS.

## 7. Investigation Status Preservation

An existing alert in the isolated recovery database was assigned the investigating status.

The historical archive was replayed.

The existing investigation status remained unchanged.

Result: PASS.

## 8. Exporter Failure Handling

| Test case | Result |
|---|---|
| Valid compressed archive | PASS |
| Corrupted gzip archive | PASS |
| No eligible historical archives | PASS |
| Empty historical archive | PASS |
| Empty current alert export | PASS |
| Malformed current JSONL export | PASS |
| Missing current alert file | PASS |
| Exporter lock contention | PASS |
| Preservation of previous valid export | PASS |
| Temporary file cleanup | PASS |

Failure cases were tested using isolated fixtures where applicable.

## 9. Database Concurrency

Current and historical ingestion processes were executed against an isolated database.

Both completed successfully without duplicate database entries.

A separate controlled test held a database write lock for approximately five seconds.

The waiting ingestion process completed successfully after the lock was released.

Result: PASS.

## 10. Automatic Historical Recovery

On December 6, 2026, the historical recovery timer automatically processed 346 archived alerts.

| Metric | Result |
|---|---:|
| Records received | 346 |
| New alerts inserted | 2 |
| Duplicates skipped | 344 |
| Rejected records | 0 |
| Total stored alerts | 346 |

The recovered alerts were generated during the previous laboratory shutdown.

| Alert ID | Agent | Rule | Priority |
|---|---|---|---|
| 1796405238.19489 | sentinelguard-collector | 506 | P4 |
| 1796405242.19846 | sentinelguard-endpoint | 506 | P4 |

Both alerts represented Wazuh agent shutdown events.

Result: PASS.

## 11. Combined Scheduled Automation

Both live and historical automation timers were activated.

The live pipeline inserted five current alerts, increasing the database count from 346 to 351.

Historical ingestion processed 346 archived alerts and correctly skipped all 346 duplicates.

Subsequent live ingestion cycles completed successfully.

No database locking failures or rejected records were observed during this test.

Result: PASS.

## 12. Final End-to-End Detection Test

A controlled HTTP request was generated within the isolated SentinelGuard network.

Test URI:

`/sg-ids-test-final-automation`

HTTP response: 404.

The request generated a Suricata signature alert and a Wazuh web security alert.

### Network Detection Alert

| Field | Value |
|---|---|
| Alert ID | 1796538640.3851 |
| Wazuh rule | 86601 |
| Wazuh level | 3 |
| Suricata signature | 1000001 |
| Category | network_detection |
| Event type | lab_test_marker |
| Priority | P4 |
| Source IP | 172.19.0.5 |
| Destination IP | 172.19.0.3 |
| Wazuh timestamp | 2026-12-06T06:30:40.879Z |
| Database insertion timestamp | 2026-12-06T06:30:48.947Z |

### Web Security Alert

| Field | Value |
|---|---|
| Alert ID | 1796538641.6022 |
| Wazuh rule | 31101 |
| Wazuh level | 5 |
| Category | web_security |
| Event type | http_client_error |
| Priority | P3 |
| Source IP | 172.19.0.5 |
| Wazuh timestamp | 2026-12-06T06:30:41.641Z |
| Database insertion timestamp | 2026-12-06T06:30:48.948Z |

Both alerts were automatically inserted into SQLite without manual ingestion.

Result: PASS.

## 13. Observed Processing Latency

| Measurement | Latency |
|---|---:|
| Suricata to Wazuh | 0.761 seconds |
| Wazuh network alert to database insertion | 8.068 seconds |
| Suricata to database insertion | 8.829 seconds |
| Wazuh web alert to database insertion | 7.307 seconds |

These measurements describe individual laboratory events.

They do not represent guaranteed production performance or exact transaction commit latency.

## 14. Final Database Verification

| Metric | Result |
|---|---:|
| Total stored alerts | 353 |
| Unique fingerprints | 353 |
| Duplicate stored fingerprints | 0 |
| Historical archive records | 346 |
| Matched historical records | 346 |
| Missing historical records | 0 |
| Historical coverage | 100% |
| Database integrity | OK |
| Foreign key violations | 0 |

### Priority Distribution

| Priority | Count |
|---|---:|
| P1 | 0 |
| P2 | 2 |
| P3 | 135 |
| P4 | 216 |

### Category Distribution

| Category | Count |
|---|---:|
| Security configuration | 280 |
| Infrastructure | 31 |
| Web security | 24 |
| Authentication | 9 |
| Network detection | 6 |
| File integrity | 3 |

## 15. Evidence

### Historical Alert Recovery

Follow-up read-only verification confirming that all 344 alerts
in the isolated recovery database exist in the production database,
with zero missing alerts and successful database integrity checks.

![Historical alert recovery](../evidence/04-alert-automation/SG-TEST-006-01-historical-alert-recovery.png)

### Investigation Status Preservation

Follow-up verification confirming that the investigation status
of rule 5712 remains preserved after historical alert replay.
The isolated database contains 344 alerts, including one
investigating alert and 343 new alerts.

![Investigation status preservation](../evidence/04-alert-automation/SG-TEST-006-02-investigation-status-preservation.png)

### Automatic Historical Recovery

Original systemd journal output showing the automatic recovery
of two previously missing alerts, accompanied by follow-up
verification confirming 100% coverage of 346 historical alerts.

![Automatic historical recovery](../evidence/04-alert-automation/SG-TEST-006-03-automatic-historical-recovery.png)

### Final End-to-End Automation

Follow-up read-only verification of the original automatically
ingested Suricata and web alerts, their recorded ingestion
latencies, and database integrity. All 353 stored alerts have
unique fingerprints.

![Final end-to-end automation](../evidence/04-alert-automation/SG-TEST-006-04-end-to-end-automation.png)

## 16. Limitations

- Tests were conducted in a controlled laboratory environment.
- The HTTP test marker was benign and did not exploit a vulnerability.
- High-volume ingestion performance was not benchmarked.
- Sustained database contention was not tested.
- Every possible log rotation race condition was not tested.
- Combined timer execution does not prove simultaneous database write transactions.
- Historical coverage applies to the verified eligible archive dataset.
- Extended recurring historical timer execution was not tested.
- Classification correctness was evaluated against defined test cases rather than general detection accuracy.

## 17. Conclusion

SentinelGuard successfully demonstrated automated security alert processing, rule-based classification, persistent storage, duplicate prevention, historical recovery and scheduled ingestion.

All defined SG-TEST-006 acceptance cases passed.

Both automation timers were stopped after final validation.
