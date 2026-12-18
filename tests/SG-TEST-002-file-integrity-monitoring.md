# SG-TEST-002 — Real-Time File Integrity Monitoring

## Test Information

- Date: December 3, 2026
- Status: PASSED
- Endpoint: sentinelguard-endpoint
- Agent ID: 002
- Wazuh version: 4.14.10
- Endpoint OS: Ubuntu 24.04.5 LTS
- Monitoring mode: Realtime

## Objective

Validate the ability of SentinelGuard to detect file
creation, modification and deletion in real time,
while independently verifying cryptographic hashes
and file metadata.

## Monitored Directory

/opt/sentinelguard/monitored/

Test file: sg-fim-test.txt

## Monitoring Configuration

The Wazuh agent was configured with the following
directory monitoring setting:

```xml
<directories realtime="yes">/opt/sentinelguard/monitored</directories>
```

Real-time monitoring initialization was verified
using the Wazuh agent logs.

## SG-TEST-002A — File Creation

### Test Procedure

```bash
sudo docker exec sentinelguard-endpoint \
bash -c 'echo "SentinelGuard FIM baseline" > /opt/sentinelguard/monitored/sg-fim-test.txt'
```

Calculate the SHA-256 hash independently:

```bash
sudo docker exec sentinelguard-endpoint \
sha256sum /opt/sentinelguard/monitored/sg-fim-test.txt
```

### Observed Results

| Parameter | Result |
|---|---|
| Rule ID | 554 |
| Rule level | 5 |
| Description | File added to the system |
| Event | Added |
| File size | 27 bytes |
| Permissions | 644 |
| Owner | root |
| Decoder | syscheck_new_entry |
| Alert timestamp (UTC) | 10:43:43.297 |
| Hash verification | Exact match |
| Status | PASSED |

### Original SHA-256

`47b086f326aaea7c89eba22bba2db3abd9e84decdc562269aa1c61c936ac7b30`

### Evidence

![File Creation Alert](../evidence/03-threat-detection/SG-TEST-002-01-file-creation-alert.png)

## SG-TEST-002B — File Modification

### Test Procedure

```bash
sudo docker exec sentinelguard-endpoint \
bash -c 'echo "SentinelGuard FIM modification test" >> /opt/sentinelguard/monitored/sg-fim-test.txt'
```

Recalculate the SHA-256 hash and compare it with
the previous hash and the Wazuh alert fields.

### Observed Results

| Parameter | Result |
|---|---|
| Rule ID | 550 |
| Rule level | 7 |
| Description | Integrity checksum changed |
| Event | Modified |
| Previous size | 27 bytes |
| Updated size | 63 bytes |
| Decoder | syscheck_integrity_changed |
| Alert timestamp (UTC) | 10:49:07.929 |
| Hash verification | Exact match |
| Status | PASSED |

### Changed Attributes

- File size
- Modification time
- MD5
- SHA-1
- SHA-256

### Original SHA-256

`47b086f326aaea7c89eba22bba2db3abd9e84decdc562269aa1c61c936ac7b30`

### Modified SHA-256

`a4d65e03668d5ddabaaad2fbeacdc60f5b1e94513dc235b836981bafc19c1e38`

### MITRE ATT&CK Mapping

- T1565.001 — Stored Data Manipulation
- Tactic: Impact

### Evidence

![File Modification Alert](../evidence/03-threat-detection/SG-TEST-002-02-file-modification-alert.png)

## SG-TEST-002C — File Deletion

### Test Procedure

```bash
sudo docker exec sentinelguard-endpoint \
rm /opt/sentinelguard/monitored/sg-fim-test.txt
```

Verify that the monitored directory is empty:

```bash
sudo docker exec sentinelguard-endpoint \
ls -la /opt/sentinelguard/monitored
```

### Observed Results

| Parameter | Result |
|---|---|
| Rule ID | 553 |
| Rule level | 7 |
| Description | File deleted |
| Event | Deleted |
| Last recorded size | 63 bytes |
| Decoder | syscheck_deleted |
| Alert timestamp (UTC) | 11:31:13.888 |
| Retained hash verification | Exact match |
| Status | PASSED |

### Last Recorded SHA-256

`a4d65e03668d5ddabaaad2fbeacdc60f5b1e94513dc235b836981bafc19c1e38`

The deletion alert retained the last recorded file
hash in the syscheck.sha256_after field. This is
not a hash calculated after deletion.

### MITRE ATT&CK Mapping

- T1070.004 — File Deletion
- T1485 — Data Destruction

Associated tactics:

- Defense Evasion
- Impact

### Evidence

![File Deletion Alert](../evidence/03-threat-detection/SG-TEST-002-03-file-deletion-alert.png)

## Alert Verification

All three alerts were verified in the Wazuh
Manager's alerts.json file and subsequently
confirmed in the Wazuh Dashboard.

```bash
sudo docker exec single-node-wazuh.manager-1 \
grep -F 'sg-fim-test.txt' \
/var/ossec/logs/alerts/alerts.json
```

## Detection Pipeline

Filesystem Event → Wazuh Syscheck →
Wazuh Agent → Wazuh Manager →
Wazuh Indexer → Wazuh Dashboard

## Test Summary

| Test ID | Scenario | Rule | Level | Result |
|---|---|---|---|---|
| SG-TEST-002A | File creation | 554 | 5 | PASS |
| SG-TEST-002B | File modification | 550 | 7 | PASS |
| SG-TEST-002C | File deletion | 553 | 7 | PASS |

## Acceptance Criteria

- [x] Real-time monitoring initialized
- [x] File creation detected
- [x] File modification detected
- [x] File deletion detected
- [x] Original SHA-256 independently verified
- [x] Modified SHA-256 independently verified
- [x] Last recorded deletion hash verified
- [x] Expected Wazuh rules triggered
- [x] MITRE ATT&CK mappings verified
- [x] Alerts indexed and visible in dashboard
- [x] Screenshot evidence collected
- [x] Test file removed after validation

## Industry Relevance

File Integrity Monitoring helps security teams
identify potentially unauthorized changes to
critical files, application directories and
system configurations.

It supports security monitoring, incident
investigation and compliance activities.

## Limitations

- Testing was limited to a controlled containerized lab.
- FIM detects changes but does not prevent them.
- Legitimate file changes can also generate alerts.
- MITRE ATT&CK mappings do not establish malicious intent.
- File ownership does not identify the actual actor.
- Detection latency was not formally benchmarked.
- Compliance mappings do not establish compliance.

## Conclusion

SentinelGuard successfully detected all three
filesystem lifecycle events in real time.

Independent hash verification confirmed the
accuracy of the recorded file integrity data.

Final result: PASSED — 3 out of 3 scenarios.
