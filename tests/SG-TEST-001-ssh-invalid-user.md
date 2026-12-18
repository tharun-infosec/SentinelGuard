# SG-TEST-001 — SSH Invalid-User Detection

## Test Information

- Date: December 3, 2026
- Status: PASSED
- Endpoint: sentinelguard-endpoint
- Agent ID: 002
- Wazuh version: 4.14.10
- Endpoint OS: Ubuntu 24.04.5 LTS

## Objective

Validate the end-to-end detection pipeline by generating
a genuine SSH invalid-user authentication event within
the isolated SentinelGuard lab network.

## Test Procedure

1. Launch a temporary client on sentinelguard-lab.
2. Attempt SSH authentication using a nonexistent user.
3. Verify the endpoint authentication log.
4. Verify alert generation on the Wazuh Manager.
5. Verify alert indexing and dashboard visibility.
6. Inspect alert fields and MITRE ATT&CK mappings.

## Observed Results

| Parameter | Result |
|---|---|
| Source IP | 172.19.0.4 |
| Destination IP | 172.19.0.2 |
| Destination port | 22 |
| Source port | 35588 |
| Attempted username | sg-invalid-user |
| Authentication | Rejected |
| Log source | /var/log/auth.log |
| Decoder | sshd |
| Rule ID | 5710 |
| Rule level | 5 |
| Event timestamp (UTC) | 10:08:18.267672 |
| Alert timestamp (UTC) | 10:08:19.475 |
| Observed detection delay | 1.207 seconds |

## MITRE ATT&CK Mapping

- T1110.001 — Password Guessing
- T1021.004 — SSH

Associated tactics:

- Credential Access
- Lateral Movement

## Detection Pipeline

SSH Client → Ubuntu Endpoint → Rsyslog →
Wazuh Agent → Wazuh Manager → Wazuh Indexer →
Wazuh Dashboard

## Acceptance Criteria

- [x] Authentication attempt rejected
- [x] Authentication event recorded
- [x] Agent collected and transmitted event
- [x] Manager decoded event
- [x] Rule 5710 triggered
- [x] Alert successfully indexed
- [x] Alert visible in dashboard
- [x] MITRE ATT&CK mapping verified

## Evidence

![Threat hunting dashboard](../evidence/03-threat-detection/SG-TEST-001-04-threat-hunting-dashboard.png)

![Alert overview](../evidence/03-threat-detection/SG-TEST-001-05-alert-overview.png)

![Alert details](../evidence/03-threat-detection/SG-TEST-001-06-alert-details.png)

### MITRE ATT&CK Mapping

![MITRE Mapping](../evidence/03-threat-detection/SG-TEST-001-07-mitre-mapping.png)

## Limitations

- This test represents a single invalid-user SSH event,
  not a confirmed brute-force attack.
- MITRE mappings do not prove successful lateral movement.
- Detection delay represents a single observation,
  not a performance benchmark.
- Testing was conducted in an authorized containerized lab.

## Conclusion

The SentinelGuard endpoint-to-SIEM detection pipeline
successfully detected, processed, indexed and visualized
a genuine SSH authentication security event.

Final result: PASSED.
