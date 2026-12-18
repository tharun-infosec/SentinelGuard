# SG-TEST-003 — Web Security Monitoring

## Test Information

- Date: December 3, 2026
- Status: PASSED
- Endpoint: sentinelguard-endpoint
- Agent ID: 002
- Wazuh version: 4.14.10
- Endpoint OS: Ubuntu 24.04.5 LTS
- Web server: Nginx
- Lab network: sentinelguard-lab
- Endpoint IP: 172.19.0.2
- Test client IP: 172.19.0.4

## Objective

Validate web server telemetry collection, log decoding,
signature-based detection and multiple-event correlation
using Wazuh in a controlled Docker lab.

## Prerequisites

- Nginx service running on port 80.
- Wazuh agent connected to the manager.
- Nginx access and error logs configured for collection.
- Wazuh logcollector initialization verified.
- Test traffic restricted to the internal lab network.

## Log Collection Configuration

```xml
<localfile>
  <log_format>apache</log_format>
  <location>/var/log/nginx/access.log</location>
</localfile>

<localfile>
  <log_format>apache</log_format>
  <location>/var/log/nginx/error.log</location>
</localfile>
```

The existing Wazuh configuration was used without
modification during these tests.

## Detection Methodology

1. Verify Nginx operation.
2. Establish normal HTTP traffic behavior.
3. Inspect installed Wazuh detection rules.
4. Validate decoding and matching using wazuh-logtest.
5. Generate controlled HTTP requests.
6. Verify Nginx access logs.
7. Verify live manager alerts.
8. Confirm dashboard indexing.
9. Collect screenshot evidence.

## SG-TEST-003A — HTTP Baseline and 404 Detection

### Test Procedure

Generate a normal HTTP request:

```bash
sudo docker run --rm --network sentinelguard-lab \
sentinelguard-endpoint:1.3 \
curl -sS -o /dev/null -w 'HTTP status: %{http_code}\n' \
http://sentinelguard-endpoint/
```

Request a nonexistent page:

```bash
sudo docker run --rm --network sentinelguard-lab \
sentinelguard-endpoint:1.3 \
curl -sS -o /dev/null -w 'HTTP status: %{http_code}\n' \
http://sentinelguard-endpoint/sg-page-not-found
```

### Observed Results

| Parameter | Normal request | Nonexistent page |
|---|---|---|
| HTTP status | 200 | 404 |
| Decoder | web-accesslog | web-accesslog |
| Logtest rule | 31108 | 31101 |
| Rule level | 0 | 5 |
| Live alert | No matching alert found | Generated |
| Result | PASS | PASS |

### Alert Information

- Timestamp (UTC): 11:39:59.724
- Alert ID: 1796297999.1192694
- Description: Web server 400 error code.
- Source IP: 172.19.0.4

A single HTTP 404 response does not establish
malicious activity.

### Evidence

![HTTP 404 Alert](../evidence/03-threat-detection/SG-TEST-003-01-http-404-alert.png)

## SG-TEST-003B — SQL Injection Signature Detection

### Test Procedure

Validate the SQL injection signature using Logtest,
then generate a controlled HTTP request:

```bash
sudo docker run --rm --network sentinelguard-lab \
sentinelguard-endpoint:1.3 \
curl -sS -o /dev/null -w 'HTTP status: %{http_code}\n' \
'http://sentinelguard-endpoint/sg-sqli-test?q=select%20test'
```

### Observed Results

| Parameter | Result |
|---|---|
| Rule ID | 31103 |
| Rule level | 7 |
| Description | SQL injection attempt |
| HTTP response | 404 |
| Decoder | web-accesslog |
| Request timestamp (UTC) | 11:55:31 |
| Alert timestamp (UTC) | 11:55:32.041 |
| Alert ID | 1796298932.1193146 |
| Logtest validation | PASS |
| Live detection | PASS |
| Dashboard verification | PASS |

### MITRE ATT&CK Mapping

- T1190 — Exploit Public-Facing Application
- Tactic: Initial Access

The request matched a predefined SQL injection
signature. No database exploitation occurred.

### Evidence

![SQL Injection Signature Alert](../evidence/03-threat-detection/SG-TEST-003-02-sqli-signature-alert.png)

## SG-TEST-003C — XSS Signature Detection

### Test Procedure

Validate the XSS signature using Logtest,
then generate a controlled HTTP request:

```bash
sudo docker run --rm --network sentinelguard-lab \
sentinelguard-endpoint:1.3 \
curl -sS -o /dev/null -w 'HTTP status: %{http_code}\n' \
'http://sentinelguard-endpoint/sg-xss-test?q=%3Cscript%3E'
```

### Observed Results

| Parameter | Result |
|---|---|
| Rule ID | 31105 |
| Rule level | 6 |
| Description | XSS attempt |
| HTTP response | 404 |
| Decoder | web-accesslog |
| Request timestamp (UTC) | 11:59:55 |
| Alert timestamp (UTC) | 11:59:56.211 |
| Alert ID | 1796299196.1193633 |
| Logtest validation | PASS |
| Live detection | PASS |
| Dashboard verification | PASS |

### MITRE ATT&CK Mapping

- T1059.007 — JavaScript
- Tactic: Execution

An inert URL-encoded script tag was used to validate
signature matching. No JavaScript execution occurred.

### Evidence

![XSS Signature Alert](../evidence/03-threat-detection/SG-TEST-003-03-xss-signature-alert.png)

## SG-TEST-003D — Multiple-Event Correlation

### Correlation Rule Configuration

| Parameter | Value |
|---|---|
| Base rule | 31101 |
| Base severity | 5 |
| Correlation rule | 31151 |
| Configured frequency | 14 |
| Timeframe | 90 seconds |
| Correlation condition | Same source IP |
| Correlation severity | 10 |

### Synthetic Logtest Validation

Fourteen synthetic HTTP 404 events were submitted
within a single Logtest session.

The correlation rule triggered on the fourteenth
event, confirming the expected threshold.

### Live Test Procedure

```bash
sudo docker run --rm --network sentinelguard-lab \
sentinelguard-endpoint:1.3 \
bash -c '
for i in $(seq 1 14); do
  printf "Request %02d: " "$i"
  curl -sS --max-time 5 -o /dev/null \
    -w "HTTP %{http_code}\n" \
    "http://sentinelguard-endpoint/sg-correlation-live-$i"
  sleep 1
done'
```

A single temporary client container was used to
maintain the same source IP throughout the test.

### Observed Results

| Parameter | Result |
|---|---|
| Total requests | 14 |
| HTTP responses | All 404 |
| Source IP | 172.19.0.4 |
| First request (UTC) | 12:09:44 |
| Final request (UTC) | 12:09:57 |
| Observed request window | 13 seconds |
| Correlation rule | 31151 |
| Rule level | 10 |
| Frequency | 14 |
| Fired times | 1 |
| Alert timestamp (UTC) | 12:09:57.875 |
| Alert ID | 1796299797.1200049 |
| Logtest validation | PASS |
| Live correlation | PASS |
| Dashboard verification | PASS |

### Correlation Analysis

The final request triggered a higher-severity alert
after the configured event threshold was reached.

The alert contained:

- full_log: Request 14, the triggering event.
- previous_output: Historical requests 3 through 13.
- frequency: Configured threshold of 14.
- firedtimes: One observed correlation rule firing.

The previous_output field provides supporting context
but does not contain the complete request history.

### MITRE ATT&CK Mapping

- T1595.002 — Vulnerability Scanning
- Tactic: Reconnaissance

Repeated HTTP errors can indicate reconnaissance,
but legitimate activity can also trigger this rule.

### Evidence

![Web Correlation Alert](../evidence/03-threat-detection/SG-TEST-003-04-web-correlation-alert.png)

## Verification Commands

Inspect Nginx access logs:

```bash
sudo docker exec sentinelguard-endpoint \
tail -n 20 /var/log/nginx/access.log
```

Launch Wazuh Logtest:

```bash
sudo docker exec -it single-node-wazuh.manager-1 \
/var/ossec/bin/wazuh-logtest
```

Inspect live test alerts:

```bash
sudo docker exec single-node-wazuh.manager-1 \
grep -E 'sg-page-not-found|sg-sqli-test|sg-xss-test|sg-correlation-live-' \
/var/ossec/logs/alerts/alerts.json
```

## Detection Pipeline

HTTP Client
→ Nginx
→ Access Log
→ Wazuh Agent Logcollector
→ Wazuh Manager
→ Filebeat
→ Wazuh Indexer
→ Wazuh Dashboard

## Test Summary

| Test ID | Scenario | Rule | Level | Result |
|---|---|---|---|---|
| SG-TEST-003A | HTTP baseline and 404 detection | 31101 | 5 | PASS |
| SG-TEST-003B | SQL injection signature | 31103 | 7 | PASS |
| SG-TEST-003C | XSS signature | 31105 | 6 | PASS |
| SG-TEST-003D | Multiple-event correlation | 31151 | 10 | PASS |

## Acceptance Criteria

- [x] Nginx service verified.
- [x] Normal HTTP traffic established.
- [x] HTTP 404 detection verified.
- [x] Normal request suppression checked.
- [x] Web log decoder verified.
- [x] SQL injection signature detected.
- [x] XSS signature detected.
- [x] Synthetic correlation validated.
- [x] Live correlation validated.
- [x] Severity escalation verified.
- [x] MITRE ATT&CK mappings verified.
- [x] Manager alerts verified.
- [x] Dashboard indexing verified.
- [x] Four evidence screenshots collected.

## Industry Relevance

Web security monitoring helps SOC analysts identify
suspicious requests, investigate application activity
and correlate repeated events.

Signature-based detection identifies known patterns,
while correlation evaluates related activity over time.

Positive and negative testing help assess detection
effectiveness and unnecessary alert generation.

## Limitations

- Testing was restricted to a controlled containerized lab.
- No actual application exploitation occurred.
- Signature matches do not establish compromise.
- HTTP 404 responses may represent legitimate activity.
- MITRE mappings do not establish attacker intent.
- Detection latency was not formally benchmarked.
- Dashboard timestamps displayed a UTC-5 offset.
- Error log collection was configured, but live error
  log detection was not independently validated.
- Correlation boundary conditions and different-source
  negative tests were not independently validated.
- Compliance mappings do not establish compliance.
- These results do not establish comprehensive attack coverage.

## Conclusion

SentinelGuard successfully demonstrated web access
log collection, decoding, signature-based detection
and multiple-event correlation.

All four defined web monitoring scenarios passed,
with live security alerts verified in the Wazuh
Manager and Dashboard.

Final result: PASSED — 4 out of 4 scenarios.
