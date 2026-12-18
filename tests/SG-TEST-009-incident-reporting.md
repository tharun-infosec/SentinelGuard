# SG-TEST-009 — Incident Reporting

## 1. Test Overview

- Test ID: SG-TEST-009
- Component: SentinelGuard Incident Reporting
- Test date: 2026-12-06
- Environment: Authorized isolated cybersecurity lab
- Report version: 1.0.0
- Overall result: PASS for executed test scenarios

## 2. Objective

Validate the generation of structured incident reports
using stored security alerts, investigation history,
and associated incident response records.

The reporting engine must retrieve data without modifying
the source databases and export reports securely in
Markdown and HTML formats.

## 3. Components Under Test

| Component | Responsibility |
|---|---|
| reporting/data_access.py | Read-only incident retrieval |
| reporting/generator.py | Structured report generation |
| reporting/renderers.py | Markdown and HTML rendering |
| reporting/exporter.py | Protected report file creation |
| reporting/cli.py | Command-line reporting interface |

## 4. Test Environment

- Python 3.13.3
- SQLite
- Kali Linux
- Chromium browser
- SentinelGuard alert database
- SentinelGuard response audit database

## 5. Report Structure

Each incident report contains nine sections:

1. Executive Summary
2. Alert Identification
3. Affected Asset and Network Details
4. Classification and MITRE ATT&CK
5. Investigation History
6. Associated Response History
7. Recommended Remediation
8. Incident Conclusion
9. Limitations and Data Quality

## 6. Test Scenario A — SSH Investigation Report

### Alert Details

| Field | Value |
|---|---|
| Wazuh rule | 5712 |
| Priority | P2 |
| Severity | High |
| Status | Resolved |
| MITRE ATT&CK | T1110 |
| Investigation records | 2 |
| Associated response records | 0 |

### Investigation Lifecycle

The authorized SSH correlation simulation generated
a security alert that was subsequently investigated
through the SentinelGuard SOC dashboard.

The recorded investigation lifecycle was:

New -> Investigating -> Resolved

The analyst confirmed that the activity was an authorized
lab simulation.

No successful authentication was observed during the
defined test.

### Validation Results

- Alert identification: PASS
- Classification retrieval: PASS
- Investigation history retrieval: PASS
- Markdown rendering: PASS
- HTML rendering: PASS
- Browser visual inspection: PASS

### Evidence

![SSH investigation report (redacted lab sample)](../evidence/07-incident-reporting/SG-TEST-009-01-ssh-investigation-report.png)

## 7. Test Scenario B — Suricata Response Report

### Alert Details

| Field | Value |
|---|---|
| Wazuh rule | 86601 |
| Suricata signature | 1000001 |
| Priority | P4 |
| Severity | Low |
| Status | New |
| Investigation records | 0 |
| Associated response records | 3 |

### Response History

The report retrieved three recorded response operations:

- Two successful containment operations.
- One successful restoration operation.

The response mechanism isolated a dedicated disposable
test client from the SentinelGuard Docker lab network.

The operation did not modify the host firewall or isolate
production infrastructure.

The report preserves the alert's existing status rather
than automatically marking it as resolved.

Response records are associated through manually supplied
alert identifiers. This association does not independently
prove attacker identity or causal attribution.

### Validation Results

- Alert identification: PASS
- Network detection classification: PASS
- Response history retrieval: PASS
- Association warning: PASS
- Markdown rendering: PASS
- HTML rendering: PASS
- Browser visual inspection: PASS

### Evidence

![Suricata response report (redacted lab sample)](../evidence/07-incident-reporting/SG-TEST-009-02-suricata-response-report.png)

## 8. Read-Only Database Verification

Both source databases were accessed using SQLite
read-only connections.

Attempted CREATE TABLE operations were rejected.

| Database | Write rejection |
|---|---|
| Alert database | PASS |
| Response database | PASS |

## 9. Rendering Security Verification

Targeted rendering tests verified:

- HTML script and markup escaping.
- Markdown table delimiter handling.
- Newline handling.
- Markdown link syntax escaping.

All four targeted escaping checks passed.

HTML reports include a restrictive Content Security
Policy and do not require external resources.

These checks do not constitute a comprehensive
renderer security assessment.

## 10. Exporter Security Verification

Test script:

`tests/verify_report_exporter.py`

| Test | Result |
|---|---|
| Existing file overwrite prevention | PASS |
| Failed write cleanup | PASS |
| Insecure directory rejection | PASS |
| Invalid fingerprint rejection | PASS |
| Path traversal rejection | PASS |
| Symbolic link directory rejection | PASS |
| Unique export filenames | PASS |
| Unsupported format rejection | PASS |
| Valid private file export | PASS |

Total: 9/9 PASS.

The tests use isolated temporary directories.

## 11. Report Storage

Generated reports are stored under:

`data/reports/`

Security controls:

- Report directory permissions: 0700.
- Report file permissions: 0600.
- Exclusive file creation.
- Unique filenames.
- Final directory symbolic link rejection.
- Cleanup after tested write failures.
- Runtime reports excluded from Git.

Eight generated reports remained present after
the exporter security tests.

## 12. Evidence Verification

Both evidence screenshots passed:

- PNG integrity verification.
- Image decoding.
- EXIF inspection.
- Unexpected metadata inspection.
- Visual inspection.

The two report images are redacted copies. Original checksums do not apply to these copies.

## 13. Automated Regression Results

| Test suite | Passed |
|---|---:|
| Existing automated unit tests | 132/132 |
| Response policy | 5/5 |
| Response audit | 15/15 |
| Response locking | 3/3 |
| Response service | 4/4 |
| Reporting exporter | 9/9 |
| Total | 168/168 |

All defined checks passed across the regression runs.

The response locking tests are now retained in:

`tests/verify_response_locking.py`

## 14. Production Database Verification

| Metric | Observed result |
|---|---|
| Security alerts | 355 |
| Investigation records | 2 |
| Response records | 3 |
| Successful response records | 3 |
| Alert database integrity | ok |
| Response database integrity | ok |
| Alert database foreign key violations | 0 |

## 15. Reproduction Commands

Activate the project virtual environment:

```bash
source .venv/bin/activate
```

Set ALERT_FINGERPRINT to the fingerprint of an SSH or Suricata alert from your own lab, then run the exporter for that record.

```bash
python -m reporting.cli --fingerprint "${ALERT_FINGERPRINT:?Set an alert fingerprint first}" --format both
```

Run exporter security tests:

```bash
PYTHONPATH=. python tests/verify_report_exporter.py
```

Run response locking tests:

```bash
PYTHONPATH=. python tests/verify_response_locking.py
```

Run the existing automated unit tests:

```bash
python -m unittest discover -s tests -p 'test_*.py' -v
```

## 16. Limitations

- Reports reflect stored observations, not independent
  proof of exploitation or attacker identity.
- Response associations rely on manually supplied
  alert identifiers.
- Analyst and operator identities are self-reported.
- Manual response operations may not appear in the audit.
- The two databases do not share an atomic read snapshot.
- Exported reports are not encrypted or digitally signed.
- Multi-format export is not an atomic operation.
- File creation is not crash-atomic.
- Ancestor directory symbolic links are not fully guarded.
- Markdown rendering behavior depends on the viewer.
- Reporting-specific edge cases require additional tests.
- Clean deployment validation remains pending.

## 17. Conclusion

The SentinelGuard reporting engine successfully generated
structured Markdown and HTML incident reports from actual
lab detection, investigation, and response records.

The executed reporting security checks and combined
regression checks passed.

The reporting capability is validated for the defined
lab scenarios, without claiming production readiness
or comprehensive cybersecurity coverage.
