# SentinelGuard
**SOC lab case study · Mari Tharun C P · December 2026**

I built SentinelGuard to answer a practical question. When an endpoint and a network sensor flag the same request, how can an analyst connect the evidence, investigate it and safely reverse a containment decision?

I tested the workflow in an isolated Docker lab on Kali Linux. A controlled HTTP request generated two distinct alerts. I traced both records, documented the investigation and tested containment and recovery on a designated lab client.

| Final validation on 8 December | Observed result |
|---|---|
| Alert storage | 394 records, 394 distinct fingerprints |
| Investigation status | 392 new, 2 resolved |
| Response history | 5 successful audit records |
| Test coverage | 12 documented suites, 168 of 168 defined regression checks passed |

These are lab measurements. The alert count measures stored records and does not represent 394 confirmed incidents. The figures come from my final integration test, SG-TEST-012.

## How the lab works

| Stage | What I built |
|---|---|
| Collect | A Wazuh agent monitored the Ubuntu endpoint. Suricata inspected network traffic and a collector forwarded its alerts to Wazuh. |
| Process | Python normalised records, assigned priority and used fingerprints to prevent duplicate storage in SQLite. |
| Investigate | A Streamlit dashboard displayed a timeline, filters and investigation notes. |
| Respond | An operator approved containment of the designated Docker client. The workflow recorded the action, supported restoration and exported incident reports. |

![Dashboard showing the priority distribution of 392 alerts](../evidence/08-final-integration/03-security-overview.png)

*Earlier dashboard capture with 392 total alerts. The later database check recorded 394 total alerts, of which 392 were still open as new.*

## One request, two signals

### 1. Compare what each sensor saw

I sent a controlled HTTP test marker. Suricata recorded the marker and the endpoint reported a web error. The timing and source connected the two observations. A web error on its own would have been weak evidence.

![Network marker and endpoint web error in the recent alerts table](../evidence/08-final-integration/02-correlated-security-alerts.png)

### 2. Document the decision

I moved the network alert from New to Investigating, recorded why the events belonged together and closed it as a controlled test. The dashboard kept both status transitions and their notes.

![Investigation history showing notes and the change to Resolved](../evidence/08-final-integration/06-resolved-investigation-history.png)

### 3. Keep containment reversible

The response workflow required human approval. I tested disconnecting the designated client from the lab network and restoring its membership. I also tested rejection of unapproved requests and duplicate completion attempts.

![Response audit test results including rejection of unapproved requests](../evidence/06-incident-response/SG-TEST-008-04-response-audit-verification.png)

### 4. Verify recovery

After restoring connectivity, I checked the HTTP response, container status and Wazuh agent health. A successful command alone would have left service recovery unverified.

![Lab recovery check with HTTP 200, running containers and active agents](../evidence/06-incident-response/SG-TEST-008-03-restored-infrastructure-health.png)

## Troubleshooting an invisible logging failure

During an endpoint migration, the Wazuh agent connected successfully, but rsyslog could not write to `/var/log/auth.log`. Restarting the old container had hidden the problem because its log file already existed.

I traced the failure to the startup script. It created the file as root with mode `0644`. After rsyslog dropped privileges, its service account could no longer write to the file. I set ownership to `syslog:adm` and mode to `0640` before rsyslog started. I rebuilt the endpoint and verified SSH event detection both before and after restart.

**Lesson learned** — A healthy agent proves connectivity. To verify monitoring, generate a known event and follow it from the source log to the alert.

## Scope and limitations

Containment was limited to a designated Docker client. Analyst names were self-reported in the lab. The integrated deployment was tested in an existing Wazuh environment. A full infrastructure rebuild and long-duration operation remain unverified.

[Final test results](../tests/SG-TEST-012-final-integration.md) · [Log permission diagnosis](troubleshooting/SG-ISSUE-008-auth-log-permissions.md) · [Project overview](../README.md)

[GitHub portfolio](https://github.com/tharun-infosec) · [Wazuh SIEM lab](https://github.com/tharun-infosec/wazuh-siem-lab) · [LinkedIn](https://www.linkedin.com/in/mari-tharun-a765a7353/)
