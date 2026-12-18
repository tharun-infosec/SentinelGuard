# SentinelGuard — Installation and Deployment Guide

## 1. Deployment Scope

SentinelGuard is a local cybersecurity monitoring and
incident response laboratory built using freely available
security tools and open-source components.

This guide documents the validated laboratory environment,
deployment prerequisites and operational procedures.

Unified infrastructure deployment has been validated
within the existing laboratory.

A completely fresh installation has not been independently
validated. Fresh-install preparation steps are provided
as guidance rather than guaranteed reproduction procedures.

Do not execute deployment commands against production
systems or unauthorized networks.

## 2. Hardware and Software Requirements

### Validated Hardware Allocation

- Architecture: AMD64
- Host operating system: Windows 11
- Hypervisor: Oracle VirtualBox
- Guest operating system: Kali Linux
- Virtual processors: 4
- Allocated RAM: 8 GiB
- Virtual disk capacity: approximately 80 GiB
- Guest network adapter: NAT

These values describe the tested environment rather
than formally established minimum requirements.

### Validated Software Versions

| Component | Version |
|---|---|
| Docker Engine | 27.5.1 |
| Docker Compose | 2.40.3 |
| Ubuntu endpoint base | 24.04 LTS |
| Wazuh | 4.14.10 |
| Suricata | 8.0.8 |
| Python | 3.13.3 |
| SQLite | 3.46.1 |
| Streamlit | 1.68.0 |
| Pandas | 3.1.2 |
| Plotly | 7.2.0 |

Additional requirements include Bash, Git, systemd,
sudo, iproute2, GPG and Chromium.

Internet connectivity is required for downloading
container images, software packages and Python dependencies.

No paid APIs or commercial security licenses are required.

## 3. Repository Preparation

The validated project directory is:

    /home/kali/SentinelGuard

Obtain the SentinelGuard repository and enter the
project directory.

```bash
cd ~/SentinelGuard
git status
```

The current systemd configuration assumes the project
is located at this exact path and runs ingestion as
the kali user and group.

Alternative installation paths and user identities
require corresponding configuration changes.

Runtime databases, generated configuration, authentication
keys, raw logs and private backups are intentionally
excluded from version control.

They must be provisioned separately.

## 4. Wazuh Backend Preparation

SentinelGuard uses an existing Wazuh single-node
Docker deployment consisting of:

- Wazuh Manager
- Wazuh Indexer
- Wazuh Dashboard

The validated Wazuh version is 4.14.10.

The backend is maintained separately from the
SentinelGuard infrastructure Compose project.

For a new backend installation, follow the official
Wazuh Docker deployment documentation:

https://documentation.wazuh.com/current/deployment-options/docker/

Use the appropriate version-specific configuration.

Generate deployment-specific certificates and credentials.
Do not publish or reuse another laboratory's private
authentication material.

The validated kernel configuration is:

    vm.max_map_count = 262144

Inspect the current value:

```bash
sysctl vm.max_map_count
```

If required for the Wazuh indexer, an authorized
administrator can configure:

```bash
sudo sysctl -w vm.max_map_count=262144
```

Persistent configuration requires an appropriate
sysctl configuration file.

Verify the backend containers:

```bash
sudo docker ps
```

Expected container names in the validated laboratory:

    single-node-wazuh.manager-1
    single-node-wazuh.indexer-1
    single-node-wazuh.dashboard-1

The alert export scripts depend on the manager's
configured container name.

Different backend naming conventions require
corresponding exporter configuration changes.

Verify backend availability and authenticated indexer
health before continuing with a new deployment.

Container running status alone does not establish
complete application health.

## 5. Internal Laboratory Network

The monitored endpoint and network log collector
communicate through an internal Docker bridge.

Network name:

    sentinelguard-lab

For a new laboratory where this network does not
already exist:

```bash
sudo docker network create \
  --driver bridge \
  --internal sentinelguard-lab
```

Inspect the network:

```bash
sudo docker network inspect sentinelguard-lab
```

The network must use the bridge driver, be internal
and contain exactly one IPv4 subnet for the current
configuration discovery script.

The Wazuh Manager must also be connected to this
network using the wazuh-manager DNS alias.

For a manager that is not already attached:

```bash
sudo docker network connect \
  --alias wazuh-manager \
  sentinelguard-lab \
  single-node-wazuh.manager-1
```

The manager retains its original backend network.

The laboratory network must not be recreated while
dependent containers are using it.

The validated subnet was 172.19.0.0/16, but Docker
may assign a different subnet on another machine.

Internal Docker networking does not provide complete
infrastructure isolation.

## 6. Container Image Preparation

SentinelGuard provides Dockerfiles for three
custom infrastructure components.

| Component | Image |
|---|---|
| Endpoint | sentinelguard-endpoint:1.5 |
| Suricata sensor | sentinelguard-suricata:1.0 |
| Wazuh collector | sentinelguard-collector:1.0 |

The Dockerfiles use a digest-pinned Ubuntu 24.04
base image.

Wazuh and Suricata packages are downloaded using
HTTPS and checked against recorded SHA-256 hashes.

Build the images from the project root:

```bash
sudo docker compose -p infrastructure \
  -f infrastructure/docker-compose.yml \
  build
```

Inspect available images:

```bash
sudo docker image ls
```

The endpoint contains OpenSSH, Nginx, rsyslog
and the Wazuh agent.

The collector contains a dedicated Wazuh agent
configured to monitor Suricata EVE JSON events.

Package availability and upstream dependencies
may change over time.

A successful image build does not independently
establish complete deployment reproducibility.

## 7. Agent Enrollment and Identity Persistence

The endpoint and collector require distinct Wazuh
authentication identities.

The validated agent names are:

    sentinelguard-endpoint
    sentinelguard-collector

Observed agent identifiers:

- Endpoint: 002
- Collector: 003

Agent identifiers are assigned by the Wazuh Manager
and may differ in a new environment.

The Compose configuration requires existing
authentication identity files at:

    data/runtime/endpoint/client.keys
    data/runtime/collector/client.keys

Both files are mounted read-only at:

    /var/ossec/etc/client.keys

Automatic creation of missing identity paths is
disabled in the Compose configuration.

### Fresh Enrollment Requirement

For a completely new deployment, enroll the endpoint
and collector with the authorized Wazuh Manager before
using the persistent identity Compose configuration.

Use a controlled temporary enrollment procedure
without the read-only identity bind mount.

The manager must be reachable through the
wazuh-manager alias.

Each agent must receive its own authentication identity.

After successful enrollment, stop the temporary
agent containers before extracting and provisioning
their authentication files.

The complete fresh enrollment procedure has not
been independently validated as a standalone
installation workflow.

Do not copy another installation's authentication
keys into a new Wazuh environment.

### Runtime Identity Permissions

The validated runtime file ownership and permissions
are:

| Identity | Numeric UID:GID | Mode |
|---|---|---|
| Endpoint | 102:103 | 0640 |
| Collector | 100:101 | 0640 |

Verify the actual Wazuh user and group identifiers
inside the corresponding images before applying
these values to another installation.

Protected identity backups use root ownership
and mode 0600.

Authentication identity directories must remain
restricted.

Never run multiple agent containers using the
same authentication identity simultaneously.

Never print, commit or publicly distribute the
contents of client.keys.

## 8. Runtime Directory Preparation

The validated directory structure includes:

    data/
    data/generated/
    data/suricata/
    data/database/
    data/runtime/
    data/runtime/endpoint/
    data/runtime/collector/
    data/identities/
    data/reports/

The following ownership and permissions were
observed in the validated laboratory:

| Directory | Owner | Mode |
|---|---|---|
| data | kali:kali | 0775 |
| data/generated | root:root | 0755 |
| data/suricata | kali:kali | 0775 |
| data/database | kali:kali | 0700 |
| data/runtime | root:root | 0755 |
| data/runtime/endpoint | root:root | 0700 |
| data/runtime/collector | root:root | 0700 |
| data/reports | kali:kali | 0700 |

The identity backup directories must be protected
separately.

The Suricata container uses supplementary groups
102 and 1000 in the validated Compose configuration.

These group identifiers are environment-specific
and must be reviewed when deploying elsewhere.

Do not resolve permission problems by making
authentication material globally readable or
granting unrestricted container privileges.

## 9. Suricata Configuration Generation

The Suricata configuration is generated dynamically
using the actual laboratory bridge and IPv4 subnet.

Validate network discovery:

```bash
sudo bash infrastructure/discover-network.sh
```

Generate the runtime configuration:

```bash
sudo bash infrastructure/generate-suricata-config.sh
```

The configuration template is stored at:

    detection/suricata/config/suricata.yaml.template

The generated configuration is stored at:

    data/generated/suricata.yaml

The generated configuration is excluded from Git.

Regenerate it if the laboratory bridge or subnet
changes.

Suricata uses host networking and AF_PACKET capture.

The sensor drops all default Linux capabilities
and explicitly receives CAP_NET_RAW.

Configuration and rule mounts are read-only.

The sensor writes EVE JSON events to:

    data/suricata/

The collector accesses the same log directory
through a read-only mount.

## 10. Unified Infrastructure Deployment

Before startup, confirm that:

- The Wazuh backend is operational.
- The internal laboratory network exists.
- The manager has the required DNS alias.
- All three custom images are available.
- Both runtime authentication files exist.
- The generated Suricata configuration exists.
- Runtime directory permissions are correct.
- No conflicting containers use the same names.
- No duplicate agent identities are running.

Validate the Compose configuration:

```bash
sudo docker compose -p infrastructure \
  -f infrastructure/docker-compose.yml \
  config --quiet
```

Start the custom infrastructure:

```bash
sudo docker compose -p infrastructure \
  -f infrastructure/docker-compose.yml \
  up -d --no-build
```

Inspect service status:

```bash
sudo docker compose -p infrastructure \
  -f infrastructure/docker-compose.yml ps
```

Review component logs:

```bash
sudo docker logs --tail 50 sentinelguard-endpoint
sudo docker logs --tail 50 sentinelguard-suricata
sudo docker logs --tail 50 sentinelguard-collector
```

Confirm both agents are active in Wazuh.

The endpoint should initialize OpenSSH, Nginx,
rsyslog and the Wazuh agent.

The Suricata sensor should initialize packet
capture and EVE JSON logging.

The collector should monitor the EVE JSON file
and communicate with the Wazuh Manager.

The final unified deployment was validated on
December 8, 2026.

## 11. Python Environment Preparation

Create a dedicated Python virtual environment
for a new project installation:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the recorded dashboard dependencies:

```bash
python -m pip install \
  -r dashboard/requirements-lock.txt
```

Validate dependencies:

```bash
python -m pip check
```

Run the automated unit tests:

```bash
python -m unittest discover \
  -s tests -p 'test_*.py' -v
```

The final validated environment passed all
132 automated unit tests.

An additional 36 response and reporting checks
were validated in the existing laboratory.

Some response verification scripts require
private laboratory inspection snapshots.

These snapshots are not included in the public
repository and must be generated separately.

## 12. Database Initialization

The alert database is stored at:

    data/database/sentinelguard.db

The response audit database is stored at:

    data/database/response.db

The alert ingestion engine manages alert database
initialization through automation/database.py.

Investigation history uses the initialization
function in automation/investigation.py.

Response audit initialization is implemented in
response/audit.py.

The relevant schema files are:

    automation/schema.sql
    automation/investigation_schema.sql
    response/audit_schema.sql

Use the application's initialization functions
rather than manually creating incompatible tables.

A fresh installation requires a writable database
directory owned by the unprivileged ingestion user.

Successful alert ingestion and investigation schema
initialization are prerequisites for dashboard use.

Existing operational databases must not be overwritten
during deployment or troubleshooting.

The standalone fresh database bootstrap procedure
requires additional reproducibility validation.

## 13. Systemd Automation Installation

The following procedure describes installation of
the existing automation scripts and unit definitions.

Review all scripts and service configurations
before installing them with root privileges.

The validated exporter installation directory is:

    /usr/local/libexec/sentinelguard/

Prepare the exporter and export directories:

```bash
sudo install -d -o root -g root -m 0755 \
  /usr/local/libexec/sentinelguard

sudo install -d -o root -g kali -m 0750 \
  /var/lib/sentinelguard/exports \
  /var/lib/sentinelguard/recovery
```

Install the two operational exporter scripts:

```bash
sudo install -o root -g root -m 0755 \
  infrastructure/scripts/export-wazuh-alerts.sh \
  /usr/local/libexec/sentinelguard/

sudo install -o root -g root -m 0755 \
  infrastructure/scripts/export-wazuh-archives.sh \
  /usr/local/libexec/sentinelguard/
```

Install the systemd service and timer definitions:

```bash
sudo install -o root -g root -m 0644 \
  infrastructure/systemd/*.service \
  /etc/systemd/system/

sudo install -o root -g root -m 0644 \
  infrastructure/systemd/*.timer \
  /etc/systemd/system/
```

Review the configured project paths, service users,
manager container name and historical recovery date.

The historical exporter currently processes eligible
archives beginning on December 3, 2026.

Adjust this date for a different laboratory.

Reload systemd:

```bash
sudo systemctl daemon-reload
```

Validate the unit definitions:

```bash
sudo systemd-analyze verify \
  /etc/systemd/system/sentinelguard-*.service \
  /etc/systemd/system/sentinelguard-*.timer
```

After confirming that the infrastructure and
database directory are ready, start both timers:

```bash
sudo systemctl start sentinelguard-export.timer
sudo systemctl start sentinelguard-recovery.timer
```

Inspect timer schedules:

```bash
systemctl list-timers --all | grep sentinelguard
```

Review ingestion logs:

```bash
sudo journalctl \
  -u sentinelguard-ingest.service \
  -n 30 --no-pager

sudo journalctl \
  -u sentinelguard-recovery-ingest.service \
  -n 30 --no-pager
```

The live exporter runs approximately fifteen
seconds after the previous exporter completes.

Historical recovery runs approximately thirty
minutes after the previous recovery exporter
completes.

Successful exports trigger their respective
ingestion services through systemd OnSuccess.

Exporters run as root. Ingestion runs as kali
with restricted filesystem and network access.

The validated laboratory starts timers manually
rather than enabling automatic startup at boot.

## 14. SOC Dashboard Startup

After alert ingestion and investigation schema
initialization have completed, activate the
Python environment:

```bash
source .venv/bin/activate
```

Start the dashboard from the project root:

```bash
PYTHONPATH=. python -m streamlit run dashboard/app.py
```

Open the following address in Chromium:

    http://127.0.0.1:8501

The dashboard is bound to the local loopback
interface.

Chromium is the validated browser.

The dashboard provides alert visualization,
filtering, investigation status management
and persistent investigation history.

Do not expose the dashboard publicly.

Authentication and role-based access control
are not implemented.

## 15. Controlled Incident Response Preparation

The response mechanism operates only on a
dedicated disposable laboratory test client.

The validated response client uses the
sentinelguard-endpoint:1.4 image.

That image was retained from the previous
endpoint implementation.

The current Compose configuration builds
endpoint version 1.5 instead.

A fresh response client deployment using
the current image requires separate validation.

The designated response client must use:

- Name: sentinelguard-response-client
- Network: sentinelguard-lab
- Role label: sentinelguard.role=response-test-client
- Non-root user: 65534:65534
- Read-only root filesystem
- All Linux capabilities dropped
- No-new-privileges enabled
- No mounted volumes
- Memory limit: 128 MiB
- CPU limit: 0.25 CPU

The client runs a sleep process rather than
the endpoint monitoring services.

Inspect the response CLI:

```bash
python -m response.cli --help
```

Review response history:

```bash
python -m response.cli history
```

The CLI defaults to dry-run mode.

Actual containment and restoration require
explicit execution authorization and operator
confirmation.

Do not target the monitored endpoint, collector,
sensor or Wazuh backend.

See the demonstration guide and SG-TEST-008
for the controlled response workflow.

## 16. Incident Reporting

The reporting engine retrieves stored alerts,
investigation history and associated response
audit records.

Identify an existing alert fingerprint and run:

```bash
python -m reporting.cli \
  --fingerprint FINGERPRINT \
  --format both
```

Replace FINGERPRINT with a valid stored alert
fingerprint.

Supported formats:

- markdown
- html
- both

Generated reports are stored in:

    data/reports/

The report directory uses mode 0700 and
generated files use mode 0600.

Reports are private runtime artifacts and
must not be committed to the public repository.

## 17. Operational Verification

Verify running containers:

```bash
sudo docker ps
```

Inspect resource utilization:

```bash
sudo docker stats --no-stream
free -h
df -h /
```

Verify database integrity:

```bash
sqlite3 data/database/sentinelguard.db \
  "PRAGMA integrity_check; PRAGMA foreign_key_check;"
```

Compare stored alerts and unique fingerprints:

```bash
sqlite3 -header -column \
  data/database/sentinelguard.db \
  "SELECT COUNT(*) AS total_alerts,
   COUNT(DISTINCT fingerprint) AS unique_alerts
   FROM alerts;"
```

The integrity check should return ok.

The foreign key check should return no rows.

The total alert count should equal the distinct
fingerprint count.

Refer to SG-TEST-012 for the final integration
acceptance criteria and observed results.

Alert counts will vary between installations.

## 18. Safe Shutdown

Stop the automation timers first:

```bash
sudo systemctl stop sentinelguard-export.timer
sudo systemctl stop sentinelguard-recovery.timer
```

Confirm that all four exporter and ingestion
services have completed before stopping the
Wazuh backend.

Inspect their state:

```bash
systemctl list-units --all \
  'sentinelguard-*.service'
```

Stop the Streamlit process using Ctrl+C in
its original terminal.

Stop the dedicated response client if running:

```bash
sudo docker stop -t 60 \
  sentinelguard-response-client
```

Stop the custom infrastructure:

```bash
sudo docker compose -p infrastructure \
  -f infrastructure/docker-compose.yml \
  stop -t 60
```

Stop the Wazuh backend using its own original
single-node Compose configuration.

Verify that the intended containers have stopped.

```bash
sudo docker ps
sudo docker ps -a
```

Review unexpected exit codes and shutdown logs.

Flush pending filesystem writes:

```bash
sync
```

Shut down the virtual machine only after
verifying the required services have stopped.

Do not remove containers, networks, volumes
or authentication files as part of routine
shutdown.

## 19. Backup and Recovery

Maintain separate protected backups of:

- Project source code and Git history.
- Agent authentication identities.
- Runtime databases.
- Wazuh configuration and credentials.
- Required Wazuh persistent data.
- Suricata runtime logs.
- Container recovery archives.
- Deployment-specific configuration.

Sensitive backups must be encrypted before
external transfer.

Verify transferred archives using SHA-256
checksums.

The endpoint filesystem recovery procedure
was validated within the existing Wazuh
environment.

The encrypted endpoint recovery archive was
successfully transferred outside the VM and
verified on December 8, 2026.

This does not establish complete infrastructure
disaster recovery.

Never restore a VM snapshot before preserving
required project files and runtime data outside
the VM.

## 20. Troubleshooting

Consult the documented troubleshooting cases
under:

    docs/troubleshooting/

These cover:

- Collector build failures.
- Compose YAML configuration errors.
- Endpoint restart failures.
- Historical archive extraction failures.
- Empty archive handling.
- Stale export prevention.
- Dashboard browser compatibility.
- Authentication log permissions.

For permission failures, inspect the actual
container user, group and mounted file ownership.

For agent connectivity failures, inspect network
membership, DNS resolution and manager availability.

For missing network alerts, verify the capture
interface, Suricata configuration and collector
log access.

Avoid destructive troubleshooting commands
such as broad Docker pruning or volume deletion.

## 21. Deployment Limitations

- Complete fresh-install reproducibility is unverified.
- Wazuh backend provisioning remains separate.
- Initial agent enrollment requires manual preparation.
- Runtime identity ownership is environment-specific.
- Manager attachment to the lab network is manual.
- Systemd paths and identities are laboratory-specific.
- Historical recovery uses a configured start date.
- Response client deployment requires manual preparation.
- Fresh response client validation remains pending.
- Dashboard authentication and RBAC are absent.
- Long-duration and enterprise-scale testing are unverified.
- Complete infrastructure disaster recovery is untested.
- Authenticated indexer health was not independently
  revalidated during the final integration stage.

SentinelGuard is a validated cybersecurity laboratory,
not a production-ready enterprise SOC platform.

## 22. Related Documentation

- [System Architecture](architecture.md)
- [Alert Automation](alert-automation.md)
- [Endpoint Migration](../tests/SG-TEST-010-endpoint-migration.md)
- [Endpoint Recovery](../tests/SG-TEST-011-endpoint-recovery.md)
- [Final Integration](../tests/SG-TEST-012-final-integration.md)

Last updated: December 8, 2026.
