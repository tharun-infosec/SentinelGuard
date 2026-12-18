# SG-TEST-007 — SOC Dashboard and Investigation Management

## 1. Test Summary

- Project: SentinelGuard
- Test ID: SG-TEST-007
- Date: 2026-12-06
- Component: SOC Dashboard
- Environment: Authorized isolated laboratory
- Result: PASS

## 2. Objectives

Validate the SentinelGuard dashboard's ability to:

- Display normalized and classified security alerts.
- Visualize alert priorities and categories.
- Display historical security alert timelines.
- Filter and search security alerts.
- Present detailed investigation information.
- Support controlled investigation status updates.
- Maintain persistent investigation history.
- Preserve investigation records during duplicate ingestion.
- Enforce read-only access for monitoring operations.

## 3. Technology Stack

| Component | Version |
|---|---|
| Python | 3.13.3 |
| Streamlit | 1.68.0 |
| Pandas | 3.1.2 |
| Plotly | 7.2.0 |
| SQLite | 3.46.1 |
| Chromium | 136.0.7103.113 |

Dashboard address:

http://127.0.0.1:8501

Database:

`data/database/sentinelguard.db`

## 4. Initial Alert Distribution

Total stored alerts: 353

### Priority Distribution

| Priority | Count |
|---|---:|
| P1 | 0 |
| P2 | 2 |
| P3 | 135 |
| P4 | 216 |
| Total | 353 |

### Category Distribution

| Category | Count |
|---|---:|
| Security configuration | 280 |
| Infrastructure | 31 |
| Web security | 24 |
| Authentication | 9 |
| Network detection | 6 |
| File integrity | 3 |
| Total | 353 |

These records represent laboratory security alerts
and configuration findings, not 353 confirmed
security incidents.

## 5. Dashboard Visualization Tests

| Test | Result |
|---|---|
| Total alert count | PASS |
| Priority distribution chart | PASS |
| Category distribution chart | PASS |
| Historical alert timeline | PASS |
| Recent alerts table | PASS |
| Investigation details | PASS |
| Empty search result handling | PASS |

The timeline displays historical security alerts
using UTC timestamps.

## 6. Filtering and Search Tests

| Test | Expected result | Result |
|---|---|---|
| No filters | 353 alerts | PASS |
| Priority P2 | 2 alerts | PASS |
| Network detection category | 6 alerts | PASS |
| Search rule 5712 | 1 alert | PASS |
| P2 and authentication | 1 alert | PASS |
| Investigating status | 1 alert during investigation | PASS |
| New status | 352 alerts during investigation | PASS |
| P2 and investigating | 1 alert during investigation | PASS |
| Nonexistent search term | 0 alerts | PASS |
| Clear all filters | 353 alerts | PASS |

The dashboard supports OR logic within individual
filter selections and AND logic across different
filter categories.

Search matching is case-insensitive and literal.

## 7. Investigation Management

### Selected Alert

| Field | Value |
|---|---|
| Alert ID | 1796304227.1205779 |
| Wazuh rule | 5712 |
| Rule level | 10 |
| Priority | P2 |
| Category | Authentication |
| MITRE ATT&CK | T1110 |
| Analyst label | lab-analyst |

The selected alert originated from an authorized
SSH invalid-user correlation simulation.

### Investigation Lifecycle

New -> Investigating -> Resolved

The alert was resolved after reviewing the
laboratory authentication evidence.

No successful authentication was observed during
the controlled test.

The alert was treated as a validated detection,
not a false positive or confirmed compromise.

### Recorded Status Transitions

| Previous status | New status | Timestamp (UTC) |
|---|---|---|
| New | Investigating | 2026-12-06T09:43:54.002Z |
| Investigating | Resolved | 2026-12-06T10:48:44.759Z |

Both transitions were recorded with analyst labels,
investigation notes and timestamps.

### Final Investigation State

- Total alerts: 353
- New alerts: 352
- Resolved alerts: 1
- Investigation history records: 2

## 8. Investigation Validation Tests

| Test | Result |
|---|---|
| Mandatory analyst validation | PASS |
| Mandatory notes validation | PASS |
| Invalid status rejection | PASS |
| Unchanged status rejection | PASS |
| Stale status update rejection | PASS |
| Missing alert rejection | PASS |
| Atomic rollback on audit insertion failure | PASS |
| Successful investigation resolution | PASS |
| Persistence across database connections | PASS |
| Alert switching and history isolation | PASS |

Alert switching was manually verified between
rules 5712 and 31151.

Rule 5712 retained its two investigation records.

Rule 31151 remained New with no investigation
history records.

Switching back to rule 5712 restored its
associated investigation history.

No additional status changes were performed
during the alert switching test.

## 9. Historical Replay Preservation

A historical export containing 346 previously
processed alerts was replayed.

| Metric | Result |
|---|---:|
| Records received | 346 |
| New alerts inserted | 0 |
| Duplicates skipped | 346 |
| Rejected records | 0 |
| Total stored alerts | 353 |
| Investigation records preserved | 2 |

The selected alert retained its Resolved status.

Database integrity checks returned `ok`.

Foreign key violations: 0.

## 10. Database Checksum Investigation

The physical database checksum changed during
the initial historical replay.

An isolated database experiment reproduced
a physical checksum change by executing schema
initialization without ingesting alerts.

The logical SQL dump checksum remained unchanged.

A subsequent isolated replay of all 346 historical
alerts also preserved the logical checksum.

Verified logical SHA-256:

`536b4653833aa49a407ee8bb273a4306cd227fb4c29a1a3853191c6204d8f324`

The actual database checksum remained unchanged
throughout the isolated replay and subsequent
automated testing.

Verified actual database SHA-256:

`86ef09a1ab6d6fc8d76cf879bc45e35ab1889a5855c533597328726a5d831d8f`

The isolated experiment demonstrated that physical
database bytes can change without altering the
logical SQL dump.

The exact original byte changes were not
retrospectively established.

Repeated schema initialization may introduce
unnecessary database writes and is a potential
future optimization.

## 11. Read-Only Monitoring Protection

The monitoring connection uses SQLite URI
read-only mode and query-only protection.

| Test | Result |
|---|---|
| Database read access | PASS |
| Query-only enforcement | PASS |
| Write operation rejection | PASS |
| Read-only mode with query-only disabled | PASS |
| Missing database rejection | PASS |
| Unsupported schema rejection | PASS |
| Database checksum preservation | PASS |
| Connection cleanup | PASS |

Investigation updates intentionally use a separate
controlled write connection.

The dashboard as a whole is therefore not
strictly read-only.

## 12. Automated Regression Testing

Command:

```bash
python -m unittest discover -s tests -p 'test_*.py' -q
```

| Test module | Tests passed |
|---|---:|
| Alert normalization | 21 |
| Alert classification | 21 |
| Database operations | 23 |
| Alert ingestion | 18 |
| Dashboard filtering | 16 |
| Investigation management | 21 |
| Dashboard database access | 12 |
| Total | 132 |

Final observed result:

```text
Ran 132 tests in 0.224s

OK
```

Failures: 0

Errors: 0

The automated tests use synthetic data,
in-memory databases and temporary database files.

## 13. System Resource Verification

| Resource | Observed value |
|---|---|
| VM RAM | 7.8 GiB |
| Used RAM | 4.8 GiB |
| Available RAM | 2.9 GiB |
| Swap used | 631 MiB |
| Swap total | 953 MiB |
| Root filesystem utilization | 69% |
| Available disk space | 24 GiB |
| Running Docker containers | 6 |
| Streamlit health endpoint | ok |

These measurements represent a point-in-time
resource snapshot, not a load or stress test.

## 14. Troubleshooting

Firefox ESR displayed a blank dashboard despite
a healthy Streamlit backend.

Chromium was used as the validated workaround.

See:

[SG-ISSUE-007](../docs/troubleshooting/SG-ISSUE-007-dashboard-browser-compatibility.md)

## 15. Screenshot Evidence

Evidence directory:

`evidence/05-soc-dashboard/`

| Evidence ID | Description |
|---|---|
| 01 | Investigating status filter |
| 02 | Investigation history persistence |
| 03 | New status filter |
| 04 | Combined priority and status filter |
| 05 | Mandatory analyst validation |
| 06 | Successful investigation update |
| 07 | Mandatory notes validation |
| 08 | Successful investigation resolution |
| 09 | Complete investigation history |
| 10 | Security overview |
| 11 | Security alert timeline |
| 12 | Web correlation investigation |
| 13 | No matching alerts |

Total screenshots: 13

PNG format and metadata were inspected.

No sensitive embedded metadata was reported.

## 16. Reproduction

From the SentinelGuard project root:

```bash
source .venv/bin/activate
python -m pip install -r dashboard/requirements-lock.txt
```

An initialized SentinelGuard alert database and
investigation history schema are required.

Start the dashboard:

```bash
PYTHONPATH=. python -m streamlit run dashboard/app.py
```

Open the dashboard in Chromium:

http://127.0.0.1:8501

Run the automated regression suite:

```bash
python -m unittest discover -s tests -p 'test_*.py' -q
```

The automated tests do not require the original
laboratory alert database.

## 17. Security Limitations

- Analyst identities are self-reported labels.
- Authentication and role-based access control
  are not implemented.
- Investigation history is not tamper-proof.
- Concurrent browser session behavior has not
  been comprehensively tested.
- Browser verification was performed manually.
- The dashboard loads alerts into memory and
  has not been tested at enterprise scale.
- Firefox compatibility remains unresolved.
- A complete clean-environment deployment has
  not yet been validated.

## 18. Final Verdict

PASS for the defined laboratory acceptance criteria.

The SentinelGuard dashboard successfully provides
security alert visualization, filtering, investigation
management and persistent investigation history.

Historical duplicate ingestion preserves investigation
state and audit records in the tested scenarios.

All 132 automated tests passed.

This result establishes validated laboratory
functionality, not enterprise production readiness.
