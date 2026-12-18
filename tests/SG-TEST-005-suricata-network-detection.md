# SG-TEST-005 — Suricata Network Detection and Wazuh Integration

## 1. Test Information

- Test ID: SG-TEST-005
- Project: SentinelGuard
- Test dates: December 3–4, 2026
- Category: Network intrusion detection and SIEM integration
- Environment: Isolated Docker laboratory
- Overall result: PASS

## 2. Objective

Validate that Suricata can monitor laboratory network traffic,
detect a controlled HTTP test marker, generate structured EVE
JSON events, and forward security alerts through a dedicated
Wazuh collector to the Wazuh Manager and Dashboard.

Additionally, verify that the detection pipeline remains
functional following Docker Compose migration and a complete
virtual machine restart.

## 3. Environment

- Suricata: 8.0.8
- Wazuh: 4.14.10
- Endpoint: Ubuntu 24.04.5 LTS
- Web server: Nginx
- Docker network: sentinelguard-lab
- Network driver: bridge
- Internal network: true
- Laboratory subnet: 172.19.0.0/16
- Capture interface: br-<lab-network-prefix>
- Capture method: AF_PACKET
- Detection mode: Passive IDS
- Collector agent ID: 003
- Endpoint agent ID: 002
- Wazuh communication: TCP 1514

Container IP addresses are dynamically assigned and may
change after a restart.

## 4. Detection Rule

    alert http any any -> $HOME_NET any (msg:"SentinelGuard HTTP test marker detected"; flow:established,to_server; http.uri; content:"/sg-ids-test"; sid:1000001; rev:1;)

Rule characteristics:

- Signature ID: 1000001
- Revision: 1
- Observed Suricata severity: 3
- Protocol: HTTP
- Direction: Established traffic toward the server
- Inspection buffer: HTTP URI
- Detection marker: /sg-ids-test

The rule detects a controlled test marker rather than
a real vulnerability or confirmed exploitation attempt.

## 5. Detection Pipeline

    Laboratory HTTP traffic
            |
            v
    Suricata AF_PACKET capture
            |
            v
    Custom signature 1000001
            |
            v
    Suricata EVE JSON
            |
            v
    Wazuh collector (Agent 003)
            |
            v
    Wazuh Manager (Rule 86601)
            |
            v
    Wazuh Indexer
            |
            v
    Wazuh Dashboard

## 6. Security Controls

- Suricata runs without privileged container mode.
- All default Linux capabilities are dropped.
- CAP_NET_RAW is explicitly granted for packet capture.
- No-new-privileges is enabled.
- Sensor configuration and rules are mounted read-only.
- Collector access to Suricata logs is read-only.
- Collector authentication material is mounted read-only.
- Authentication material is excluded from Git.
- Endpoint and collector use the internal laboratory network.
- Suricata memory limit: 768 MiB.
- Collector memory limit: 256 MiB.

Suricata uses host networking for bridge packet capture.
This is a documented isolation limitation.

## 7. Positive Test Results

### 7.1 Standalone Suricata Detection

- Date: December 3, 2026
- Timestamp: 16:14:37.398328 UTC
- Request: GET /sg-ids-test
- HTTP response: 404
- Signature ID: 1000001
- Source IP: 172.19.0.4
- Destination IP: 172.19.0.2
- Action: allowed
- Result: PASS

### 7.2 Initial Wazuh Integration

- Request: GET /sg-ids-test-integration
- Suricata timestamp: 2026-12-03T16:42:35.326904+0000
- Wazuh timestamp: 2026-12-03T16:42:36.616+0000
- Flow ID: 1121649279691010
- Wazuh alert ID: 1796316156.1208462
- Agent ID: 003
- Wazuh rule ID: 86601
- Wazuh alert level: 3
- Observed delivery delay: 1.289096 seconds
- Dashboard verification: PASS
- Result: PASS

### 7.3 Post-Compose Regression

- Request: GET /sg-ids-test-postcompose
- Suricata timestamp: 2026-12-03T17:28:01.068663+0000
- Wazuh timestamp: 2026-12-03T17:28:02.160+0000
- Flow ID: 288749735223844
- Wazuh alert ID: 1796318882.1211348
- Agent ID: 003
- Wazuh rule ID: 86601
- Wazuh alert level: 3
- Observed delivery delay: 1.091337 seconds
- Dashboard verification: PASS
- Result: PASS

### 7.4 Post-Reboot Regression

- Request: GET /sg-ids-test-postreboot
- Suricata timestamp: 2026-12-04T10:30:06.688085+0000
- Wazuh timestamp: 2026-12-04T10:30:08.522+0000
- Flow ID: 1828098597311520
- Community ID: 1:f8uG7qoiRK9CXtKaiG4JUiisAfQ=
- Source IP: 172.19.0.5
- Destination IP: 172.19.0.3
- Destination port: 80
- HTTP response: 404
- Wazuh alert ID: 1796380208.12076
- Agent ID: 003
- Wazuh rule ID: 86601
- Wazuh alert level: 3
- Observed delivery delay: 1.833915 seconds
- Dashboard verification: PASS
- Result: PASS

## 8. Negative Test Results

Normal HTTP requests to the endpoint root path returned
HTTP 200 and were captured by Suricata without triggering
the custom test-marker signature.

| Scenario | Suricata count | Wazuh count | Result |
|---|---|---|---|
| Standalone benign traffic | 1 to 1 | Not applicable | PASS |
| Initial integration | 2 to 2 | 1 to 1 | PASS |
| Post-Compose | 3 to 3 | 2 to 2 | PASS |
| Post-reboot sensor recovery | 3 to 3 | Collector stopped | PASS |
| Final post-reboot regression | 4 to 4 | 1 to 1 | PASS |

Wazuh counts are scoped to the corresponding daily alert
files. December 3 and December 4 counts are not cumulative.

### Final Negative Regression Evidence

- Timestamp: 2026-12-04T10:37:43.065086+0000
- Request: GET /
- HTTP response: 200
- Flow ID: 2238727944975708
- Source IP: 172.19.0.5
- Destination IP: 172.19.0.3
- Suricata signature count: 4 before and after
- Current-day matching Wazuh alerts: 1 before and after
- Result: PASS

The December 3 archived alert file was inspected on
December 4 and contained exactly the two expected
integration alerts.

## 9. Recovery and Persistence

The laboratory was shut down and restarted between
December 3 and December 4.

The following were verified:

- Laboratory bridge and subnet remained unchanged.
- Generated Suricata configuration remained valid.
- Historical Suricata logs were preserved.
- Existing sensor container restarted successfully.
- Live HTTP packet capture resumed.
- Collector authentication material matched its backup.
- Collector reconnected using existing agent ID 003.
- No new agent enrollment was required.
- New detection alerts reached the Wazuh Dashboard.
- No unexpected duplicate matching alerts were observed.

An endpoint startup failure was encountered during
recovery and resolved separately under SG-ISSUE-003.

## 10. Observed Performance

| Integration scenario | Delivery delay |
|---|---:|
| Initial integration | 1.289096 seconds |
| Post-Compose | 1.091337 seconds |
| Post-reboot | 1.833915 seconds |

These measurements represent individual observed
Suricata-to-Wazuh alert timestamp differences.

They do not constitute a formal performance benchmark.

Post-reboot Suricata resource observation:

- CPU usage: 0.69%
- Memory usage: 49.96 MiB
- Memory limit: 768 MiB
- Memory utilization: 6.51%

## 11. Screenshot Evidence

- [Initial integration](../evidence/03-threat-detection/SG-TEST-005-01-suricata-wazuh-integration.png)
- [Post-Compose integration](../evidence/03-threat-detection/SG-TEST-005-02-post-compose-integration.png)
- [Post-reboot integration](../evidence/03-threat-detection/SG-TEST-005-03-post-reboot-integration.png)

Dashboard timestamps use a UTC-5 display offset.
Raw Suricata and Wazuh timestamps are recorded in UTC.

## 12. Known Limitations

- Suricata is configured as a passive IDS, not an IPS.
- The test signature detects a harmless HTTP marker.
- No actual vulnerability exploitation was performed.
- Negative tests validate the custom signature only.
- Enterprise-wide false-positive rates were not measured.
- SIOCETHTOOL permission warnings remain during startup.
- The impact of interface offloading on capture accuracy
  has not been fully established.
- Host networking provides broader network access than
  an isolated container network.
- Wazuh rule 86601 assigns a fixed alert level of 3.
- Collector authentication key rotation requires
  controlled maintenance.
- Benign event ingestion by the manager was not
  independently established by the negative tests.
- Log rotation and long-duration performance testing
  remain pending.
- Automated incident response is outside this test scope.

## 13. Conclusion

Suricata successfully detected controlled HTTP test
traffic and generated structured network security events.

The dedicated Wazuh collector forwarded these events
to the Wazuh Manager, where rule 86601 generated
searchable security alerts.

Positive and negative regression tests confirmed that
the detection pipeline remained operational following
Docker Compose migration and a virtual machine restart.

The defined SG-TEST-005 integration checks passed.

Final status: PASS
