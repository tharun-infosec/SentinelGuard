# SG-ISSUE-002 — Docker Compose YAML Configuration Error

## Issue Information

- Issue ID: SG-ISSUE-002
- Date: December 3, 2026
- Component: Docker Compose infrastructure
- Status: Resolved

## Problem

During the migration of the Suricata sensor and
Wazuh collector to Docker Compose, the Compose
configuration failed validation.

The service definition contained incorrectly indented
configuration entries.

## Root Cause

A manual YAML editing error introduced incorrect
indentation around the collector service definition.

YAML uses indentation to represent hierarchical
relationships between configuration entries.

Incorrect indentation can change the interpreted
structure or produce an invalid configuration.

## Resolution

The affected configuration lines were inspected
and their indentation was corrected.

The correction was performed using:

    sed -i '41,44s/^  //' infrastructure/docker-compose.yml

This command removed two leading spaces from the
specified lines in the configuration at that time.

The line numbers are historical and should not be
reused without inspecting the current file.

## Validation

The corrected configuration was validated using:

    sudo docker compose -f infrastructure/docker-compose.yml config --quiet

Configuration validation passed.

The Suricata sensor and Wazuh collector were then
migrated to Compose-managed containers.

Subsequent runtime validation confirmed:

- Successful sensor startup.
- Continued packet capture.
- Historical log preservation.
- Collector identity preservation.
- Successful manager connectivity.
- Positive detection regression.
- Negative detection regression.
- Successful recovery following a VM restart.

## Safety Considerations

The original sensor and collector containers were
preserved as stopped rollback containers.

Historical logs and collector authentication material
were backed up before migration.

The endpoint container was not recreated during
this migration.

## Lessons Learned

- YAML indentation is structurally significant.
- Configuration validation should precede deployment.
- Existing working containers should be preserved
  during controlled infrastructure migration.
- Successful configuration validation does not replace
  runtime testing.

## Preventive Measures

- Inspect service definitions after manual editing.
- Use consistent YAML indentation.
- Run Docker Compose configuration validation before
  starting or recreating services.
- Preserve rollback options during infrastructure changes.
- Perform positive and negative regression tests.

## Final Status

Resolved.

The Suricata sensor and Wazuh collector operate
successfully under Docker Compose.

Complete endpoint migration remains pending.

Integration evidence is documented in
[SG-TEST-005](../../tests/SG-TEST-005-suricata-network-detection.md).
