# SentinelGuard — Demonstration Guide

## 1. Project Overview

SentinelGuard is an open-source cybersecurity laboratory
that demonstrates an integrated Security Operations
Center workflow.

The project combines endpoint monitoring, network
intrusion detection, centralized alert processing,
analyst investigation, controlled incident response
and structured incident reporting.

All demonstrations must remain within the authorized
local laboratory.

## 2. Demonstration Objectives

The demonstration illustrates:

- Endpoint authentication monitoring.
- File integrity monitoring.
- Web security monitoring.
- Network intrusion detection.
- Centralized Wazuh alert collection.
- Automated alert normalization and classification.
- Duplicate-safe database ingestion.
- SOC dashboard investigation.
- Human-approved network containment.
- Audited restoration.
- Structured incident reporting.

## 3. Architecture Overview

The operational workflow is:

    Endpoint and Network Events
                |
                v
         Wazuh Manager
                |
                v
       Scheduled Alert Export
                |
                v
       Python Alert Processing
                |
                v
          SQLite Database
                |
                v
          SOC Dashboard
                |
                v
       Analyst Investigation
                |
                v
       Human-Approved Response
                |
                v
         Incident Reporting

Response execution is a separate operator-controlled
CLI workflow rather than an automatic dashboard action.

## 4. Demonstration Prerequisites

The existing SentinelGuard laboratory must be
configured and operational.

Verify running containers:

```bash
sudo docker ps
```

Verify automation timers:

```bash
systemctl list-timers --all | grep sentinelguard
```

Activate the Python environment:

```bash
cd ~/SentinelGuard
source .venv/bin/activate
```

The monitored endpoint and collector must have
active Wazuh agent connections.

The response client must be the authorized disposable
laboratory container.

See installation.md for deployment prerequisites.

## 5. Dashboard Demonstration

Start the dashboard if it is not already running:

```bash
PYTHONPATH=. python -m streamlit run dashboard/app.py
```

Open Chromium and navigate to:

    http://127.0.0.1:8501

Demonstrate the following dashboard capabilities:

- Total alert count.
- Priority distribution.
- Security event categories.
- Alert timeline.
- Recent security alerts.
- Alert filtering.
- Investigation status management.
- Investigation history.

Explain that the dashboard uses SQLite rather
than directly querying the Wazuh indexer.

The dashboard provides a customized analyst
workflow on top of Wazuh security telemetry.

## 6. Controlled Network Detection

Generate a benign HTTP test marker using the
designated response client.

```bash
sudo docker exec sentinelguard-response-client \
  curl -sS -o /dev/null \
  -w 'HTTP status: %{http_code}\n' \
  http://sentinelguard-endpoint/sg-ids-test-demo
```

The expected HTTP response is 404.

The request contains a controlled marker recognized
by the custom Suricata detection rule.

It does not exploit an application vulnerability.

Expected detection identifiers:

| Detection | Identifier |
|---|---|
| Suricata signature | 1000001 |
| Wazuh network rule | 86601 |
| Wazuh web rule | 31101 |
| Network alert priority | P4 |
| Web alert priority | P3 |

The network detection originates from Suricata
EVE JSON telemetry.

The web security detection originates from the
endpoint Nginx access log.

Allow sufficient time for Wazuh processing and
scheduled SentinelGuard ingestion.

Alert delivery time may vary.

## 7. Alert Processing Verification

Query recent relevant alerts:

```bash
sqlite3 -header -column \
  data/database/sentinelguard.db \
  "SELECT alert_id, timestamp, rule_id,
   priority, status
   FROM alerts
   WHERE rule_id IN ('86601', '31101')
   ORDER BY timestamp DESC
   LIMIT 10;"
```

Identify the newly generated alerts using their
timestamps and detection identifiers.

Explain the automation workflow:

1. Wazuh generates structured security alerts.
2. A privileged exporter retrieves the alert data.
3. Validated JSONL is published locally.
4. An unprivileged Python service processes the data.
5. Normalization produces consistent alert fields.
6. Classification assigns categories and priorities.
7. SQLite stores alerts using unique fingerprints.

Historical recovery can recover eligible missed
records without duplicating existing alerts.

## 8. Investigation Demonstration

Locate the newly generated network detection
alert in the dashboard.

Review its available information:

- Alert identifier.
- Detection timestamp.
- Rule identifier.
- Source and destination IP addresses.
- Reporting agent.
- Priority and category.
- Classification reason.
- Recommended investigation actions.

Change the alert status from new to investigating.

Use a laboratory analyst identifier and record
the controlled test context.

Example investigation note:

    Controlled HTTP marker detected by Suricata.
    Reviewing the associated endpoint web alert
    and preparing authorized response validation.

Verify that the investigation history contains
the new status transition.

The analyst identifier is self-reported and does
not represent authenticated user identity.

## 9. Response Target Verification

The response mechanism must only target the
designated disposable laboratory client.

Retrieve its full container identifier:

```bash
CLIENT_ID=$(sudo docker inspect \
  --format '{{.Id}}' \
  sentinelguard-response-client)
```

Inspect the client state:

```bash
sudo docker inspect \
  --format '{{.State.Running}} {{json .NetworkSettings.Networks}}' \
  "$CLIENT_ID"
```

Identify the monitored endpoint address:

```bash
ENDPOINT_IP=$(sudo docker inspect \
  --format '{{(index .NetworkSettings.Networks "sentinelguard-lab").IPAddress}}' \
  sentinelguard-endpoint)
```

Verify baseline connectivity:

```bash
sudo docker exec sentinelguard-response-client \
  curl --max-time 5 -sS -o /dev/null \
  -w 'HTTP status: %{http_code}\n' \
  "http://$ENDPOINT_IP/"
```

Expected baseline result: HTTP 200.

Do not proceed if the target identity or baseline
connectivity is unexpected.

## 10. Containment Dry Run

Replace ALERT_ID with the newly investigated
network alert identifier.

```bash
python -m response.cli contain \
  --container-id "$CLIENT_ID" \
  --operator lab-analyst \
  --reason "Authorized laboratory demonstration" \
  --alert-id ALERT_ID
```

The default dry-run mode validates the requested
action without modifying network membership.

Explain the response safety controls:

- Exact container identity validation.
- Dedicated response target restrictions.
- Internal network validation.
- Explicit operator approval.
- Request auditing.
- Post-execution verification.
- Protection against concurrent response operations.

## 11. Authorized Containment

Execute containment only after reviewing the
successful dry-run result.

```bash
python -m response.cli contain \
  --container-id "$CLIENT_ID" \
  --operator lab-analyst \
  --reason "Authorized containment demonstration" \
  --alert-id ALERT_ID \
  --execute
```

Follow the CLI confirmation instructions using
the exact requested confirmation phrase.

Verify network membership:

```bash
sudo docker inspect \
  --format '{{.State.Running}} {{json .NetworkSettings.Networks}}' \
  "$CLIENT_ID"
```

Expected result:

- Container remains running.
- Network membership is empty.

Repeat the baseline HTTP connectivity command
from Section 9.

Connectivity to the monitored endpoint should
fail after successful containment.

The monitored endpoint, collector, sensor and
Wazuh backend must remain unaffected.

This response isolates a Docker test client.
It is not a general-purpose endpoint quarantine
or firewall-based IP blocking mechanism.

## 12. Authorized Restoration

Restore the same response client using the CLI.

```bash
python -m response.cli restore \
  --container-id "$CLIENT_ID" \
  --operator lab-analyst \
  --reason "Restore authorized demonstration client" \
  --alert-id ALERT_ID \
  --execute
```

Follow the required operator confirmation.

Verify that the client is connected to the
authorized laboratory network.

Repeat the baseline connectivity command.

Expected result: HTTP 200.

Review the recorded response history:

```bash
python -m response.cli history
```

Both successful actions should appear in the
response audit history.

If an operation becomes uncertain, stop the
demonstration and inspect the actual container
state before attempting additional actions.

Do not bypass unresolved audit states.

## 13. Investigation Closure

Return to the dashboard.

Review the selected alert and the investigation
history.

After successful containment and restoration,
transition the alert to resolved.

Example closure note:

    Authorized laboratory test marker confirmed.
    Associated endpoint and network alerts reviewed.
    Controlled containment and restoration verified.
    No actual security compromise established.

Verify that both investigation transitions
are recorded.

## 14. Incident Report Generation

Retrieve the fingerprint for the selected
alert identifier.

Replace ALERT_ID with the actual alert ID.

```bash
sqlite3 -header -column \
  data/database/sentinelguard.db \
  "SELECT fingerprint, alert_id, status
   FROM alerts
   WHERE alert_id = 'ALERT_ID';"
```

Confirm that the selected record is correct.

Generate both report formats using its fingerprint:

```bash
python -m reporting.cli \
  --fingerprint FINGERPRINT \
  --format both
```

Replace FINGERPRINT with the actual value.

The generated reports include:

- Executive summary.
- Alert identification.
- Asset and network information.
- Security classification.
- Investigation history.
- Associated response history.
- Recommended remediation.
- Incident conclusion.
- Limitations and data quality.

Open the generated HTML report locally in Chromium.

Explain that response associations are manually
supplied and do not establish verified attribution.

Reports are private runtime artifacts.

## 15. Regression Testing Demonstration

Run the automated unit tests:

```bash
python -m unittest discover \
  -s tests -p 'test_*.py' -v
```

The final validated environment passed all
132 unit tests.

Additional verification modules include:

```bash
python -m tests.verify_response_policy
python -m tests.verify_response_audit
python -m tests.verify_response_service
python -m tests.verify_response_locking
python -m tests.verify_report_exporter
```

Some response verification modules require
private laboratory inspection snapshots.

The final combined result was 168 successful
defined regression checks.

These checks do not establish comprehensive
security or production readiness.

## 16. Final Validation Evidence

The December 8, 2026 integration test recorded:

| Metric | Observed result |
|---|---|
| Documented test suites | 12 passed |
| Defined regression checks | 168 passed |
| Stored alerts | 394 |
| Unique fingerprints | 394 |
| Duplicate fingerprints | 0 |
| Resolved alerts | 2 |
| Investigation records | 4 |
| Successful response audit records | 5 |
| Screenshots included in this snapshot | 48 of 48 |
| Documented troubleshooting issues | 8 |

These are historical laboratory measurements.

New demonstrations will produce different counts.

## 17. Screenshot-Based Demonstration

If live infrastructure is unavailable, use
the recorded integration evidence.

### Security Overview

![Security overview](../evidence/08-final-integration/03-security-overview.png)

### Integrated Detection

![Correlated alerts](../evidence/08-final-integration/02-correlated-security-alerts.png)

### Investigation History

![Investigation history](../evidence/08-final-integration/06-resolved-investigation-history.png)

### Incident reporting and response

Use the [investigation walkthrough](lab-case-study.md) and [report checks](../tests/SG-TEST-009-incident-reporting.md) with the redacted report samples.

Clearly distinguish recorded evidence from
live demonstration results.

## 18. Suggested Interview Walkthrough

### Short Project Introduction

SentinelGuard is an open-source SOC laboratory
that integrates Wazuh endpoint monitoring,
Suricata network detection, Python alert
automation, SQLite storage and a Streamlit
investigation dashboard.

It demonstrates the security incident lifecycle
from detection through analyst investigation,
human-approved containment, restoration and
structured incident reporting.

### Technical Walkthrough

Explain the project in the following order:

1. Problem statement and project objectives.
2. Laboratory architecture and isolation.
3. Endpoint and network telemetry.
4. Centralized alert generation.
5. Normalization and priority classification.
6. Database persistence and deduplication.
7. Dashboard investigation workflow.
8. Controlled response safety boundaries.
9. Incident report generation.
10. Testing, troubleshooting and limitations.

Discuss actual implementation decisions and
observed troubleshooting cases.

Distinguish personal understanding and work
from AI-assisted implementation.

Do not claim independent implementation of
components that were developed with assistance.

## 19. Security and Demonstration Boundaries

- Use only authorized laboratory infrastructure.
- Do not generate attacks against external systems.
- Never disclose authentication keys or passwords.
- Never publish raw private logs or runtime databases.
- Do not target infrastructure containers for containment.
- Restore the response client after successful isolation.
- Do not present simulated events as real compromises.
- Do not claim production readiness.
- Do not claim complete fresh-install reproducibility.
- Do not claim complete disaster recovery validation.

## 20. Related Documentation

- [Installation Guide](installation.md)
- [System Architecture](architecture.md)
- [Alert Automation](alert-automation.md)
- [Incident Response Tests](../tests/SG-TEST-008-incident-response.md)
- [Incident Reporting Tests](../tests/SG-TEST-009-incident-reporting.md)
- [Final Integration Tests](../tests/SG-TEST-012-final-integration.md)

Last updated: December 8, 2026.
