# SG-ISSUE-006 — Stale Export Prevention

## Status

Resolved and validated.

## Affected Components

- `infrastructure/scripts/export-wazuh-alerts.sh`
- `infrastructure/systemd/sentinelguard-export.service`

## Problem

The live exporter could return a successful exit status when another exporter process held the execution lock.

An empty current alert export could also be treated as successful.

Because systemd used OnSuccess to trigger downstream ingestion, a successful skip could cause ingestion of a previously published export.

## Root Cause

The initial exporter did not adequately distinguish successful publication of fresh data from skipped execution.

Systemd interpreted exit status 0 as successful service completion.

## Resolution

The exporter was updated to use the following exit status convention:

| Exit status | Meaning |
|---|---|
| 0 | Valid export successfully published |
| 1 | Export or validation failure |
| 3 | Execution skipped because of lock contention or empty current data |

Non-successful execution preserves the previous valid export.

The service does not configure exit status 3 as a successful exit because doing so could trigger OnSuccess and reintroduce stale ingestion.

## Validation

| Test case | Result |
|---|---|
| Exporter lock contention | Exit status 3 |
| Empty current alert file | Exit status 3 |
| Malformed JSONL | Exit status 1 |
| Missing current alert file | Exit status 1 |
| Previous export preservation | PASS |
| Temporary file cleanup | PASS |
| Valid export regression | PASS |

A controlled systemd lock contention test returned exit status 3.

The published export and production database checksums remained unchanged.

After releasing the lock and resetting the service failure state, successful export and automatic ingestion resumed.

## Operational Trade-off

Expected skip conditions can appear as failed systemd service executions.

This is intentional in the current implementation to prevent OnSuccess from triggering ingestion when fresh data has not been published.

A future implementation could introduce more detailed orchestration and monitoring of skipped executions.

## Lessons Learned

- Process exit codes are part of an automation interface.
- Successful execution and successful data publication are different conditions.
- Downstream services must not be triggered solely by ambiguous success signals.
- Deduplication complements reliable orchestration but does not replace it.

## Final Result

PASS. The corrected exporter prevents stale ingestion triggers under the tested skip conditions.
