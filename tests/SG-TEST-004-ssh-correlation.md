# SG-TEST-004 — SSH Event Correlation

## 1. Test Information

- Project: SentinelGuard
- Test ID: SG-TEST-004
- Date: 2026-12-03
- Category: Authentication Security
- Wazuh Version: 4.14.10
- Test Status: PASS

## 2. Objective

Validate Wazuh's ability to correlate repeated SSH
invalid-user events from the same source IP and
generate a higher-severity security alert.

## 3. Test Environment

| Component | Value |
|---|---|
| Target | sentinelguard-endpoint |
| Agent ID | 002 |
| Target IP | 172.19.0.2 |
| Client IP | 172.19.0.4 |
| Network | sentinelguard-lab |
| Protocol | SSH |
| Destination Port | 22 |
| Log Source | /var/log/auth.log |

All live testing was conducted inside the authorized
internal Docker lab network.

## 4. Detection Logic

The installed Wazuh SSH ruleset was inspected at:

`/var/ossec/ruleset/rules/0095-sshd_rules.xml`

| Parameter | Value |
|---|---|
| Base Rule | 5710 |
| Base Severity | 5 |
| Correlation Rule | 5712 |
| Correlation Severity | 10 |
| Frequency | 8 |
| Timeframe | 120 seconds |
| Ignore Period | 60 seconds |
| Correlation Condition | Same source IP |
| MITRE ATT&CK | T1110 - Brute Force |

No custom detection rules were required.

## 5. Synthetic Rule Validation

The Wazuh log testing utility was launched:

```bash
sudo docker exec -it single-node-wazuh.manager-1 \
/var/ossec/bin/wazuh-logtest
```

Example synthetic event:

```text
Dec  3 18:00:01 sentinelguard-endpoint sshd[2101]: Invalid user sg-correlation-test from 192.0.2.50 port 45001
```

The source IP belongs to a reserved documentation range.

The base event matched rule 5710 with severity 5.

Repeated events triggered rule 5712 with severity 10
and frequency 8.

The original event was submitted twice in the same
session. The correlation triggered at the seventh
distinct synthetic timestamp because eight matching
events had been processed.

Synthetic correlation validation: PASS.

## 6. Live Test Execution

Eight controlled SSH connection attempts were generated
from a single temporary Docker client.

```bash
sudo docker run --rm --network sentinelguard-lab \
  sentinelguard-endpoint:1.3 \
  bash -c '
    for i in $(seq 1 8); do
      echo "=== SSH test attempt $i/8 ==="
      ssh -o StrictHostKeyChecking=accept-new \
          -o BatchMode=yes \
          -o ConnectTimeout=5 \
          sg-correlation-live@sentinelguard-endpoint
      sleep 1
    done
  '
```

All eight connections were rejected.

No passwords were guessed and no successful
authentication occurred.

## 7. Endpoint Log Verification

```bash
sudo docker exec sentinelguard-endpoint \
grep "Invalid user sg-correlation-live" /var/log/auth.log
```

```bash
sudo docker exec sentinelguard-endpoint \
grep -c "Invalid user sg-correlation-live" /var/log/auth.log
```

Observed event count: 8.

| Event | Timestamp (UTC) | Source Port |
|---|---|---|
| 1 | 13:23:37.965699 | 38870 |
| 2 | 13:23:39.124163 | 38886 |
| 3 | 13:23:40.271462 | 38894 |
| 4 | 13:23:41.415542 | 38904 |
| 5 | 13:23:42.559566 | 38918 |
| 6 | 13:23:43.707609 | 38924 |
| 7 | 13:23:44.855302 | 38928 |
| 8 | 13:23:46.019845 | 50112 |

All events originated from 172.19.0.4.

Total event duration: approximately 8.054 seconds.

Endpoint log verification: PASS.

## 8. Manager Alert Verification

The manager generated seven individual rule 5710
alerts followed by one rule 5712 correlation alert.

| Parameter | Observed Result |
|---|---|
| Alert ID | 1796304227.1205779 |
| Rule ID | 5712 |
| Severity | 10 |
| Frequency | 8 |
| Fired Times | 1 |
| Alert Timestamp (UTC) | 13:23:47.445 |
| Source IP | 172.19.0.4 |
| Source User | sg-correlation-live |
| Agent | sentinelguard-endpoint |
| Decoder | sshd |
| MITRE Technique | T1110 |
| MITRE Tactic | Credential Access |

The exact alert was retrieved using:

```bash
sudo docker exec single-node-wazuh.manager-1 \
grep '1796304227.1205779' \
/var/ossec/logs/alerts/alerts.json | \
python3 -m json.tool
```

The previous_output field contained seven historical
events. The full_log field contained the eighth
triggering event.

Observed final-event-to-alert delay was approximately
1.425 seconds.

This is a single observed measurement, not a formal
performance benchmark.

Manager correlation verification: PASS.

## 9. Troubleshooting

The initial JSON extraction command failed because
jq was not installed on the Kali VM.

Python's built-in json module was used instead.

No additional packages were installed.

The broad text-filtering output also contained
14 historical web alerts because the search substring
sg-correlation-live was shared by the SSH test username
and the earlier web correlation test request paths.

This was a search-filtering issue rather than a
detection or event correlation failure.

Those records were excluded from SSH test results.

The specific correlation alert was subsequently
verified using its unique alert ID.

## 10. Dashboard Verification

The indexed alert was inspected in Wazuh Discover.

The dashboard displayed the same alert ID, agent,
source IP, rule ID, severity and frequency as the
manager-generated JSON.

The dashboard displayed the timestamp in UTC-5:

2026-12-03 08:23:47.445

Dashboard verification: PASS.

## 11. Evidence

![SSH correlation alert](../evidence/03-threat-detection/SG-TEST-004-01-ssh-correlation-alert.png)

## 12. SOC Investigation

- Classification: True positive, authorized simulation.
- Activity: Repeated SSH invalid-user attempts.
- Detection severity: Wazuh level 10.
- Successful authentication: None observed.
- Confirmed compromise: None.
- Containment: Not performed.

In a production environment, an analyst should
investigate the source IP, authentication history,
asset context and potential successful logins before
deciding whether containment is appropriate.

## 13. Acceptance Criteria

| Criterion | Result |
|---|---|
| Synthetic base rule detection | PASS |
| Synthetic event correlation | PASS |
| Eight rejected SSH connections | PASS |
| Eight endpoint log entries | PASS |
| Same source IP | PASS |
| Events within 120 seconds | PASS |
| Manager correlation alert | PASS |
| Severity 10 | PASS |
| Dashboard visibility | PASS |
| Screenshot evidence | PASS |

## 14. Limitations

- Actual password guessing was not performed.
- Successful account compromise was not demonstrated.
- Different-source correlation behavior was not tested.
- Time-window boundary behavior was not tested.
- The 60-second suppression period was not tested.
- Automated containment was not tested.
- Synthetic events included one duplicate submission.
- Alert processing latency was not formally benchmarked.

## 15. Final Result

PASS.

The end-to-end SSH detection pipeline successfully
collected, decoded, correlated, indexed and displayed
eight controlled invalid-user events using the
built-in Wazuh correlation rule 5712.
