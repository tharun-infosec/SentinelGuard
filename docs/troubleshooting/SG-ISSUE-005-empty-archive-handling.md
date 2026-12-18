# SG-ISSUE-005 — Empty Historical Archive Handling

## Status

Resolved and validated.

## Affected Component

`infrastructure/scripts/export-wazuh-archives.sh`

## Problem

The historical exporter could replace a previously valid export with an empty file when no eligible historical archives were available.

This reduced the reliability of historical recovery.

## Root Cause

The initial exporter did not adequately distinguish between successful extraction, absence of eligible archives and extraction producing no valid records.

An empty output could therefore reach the publication stage.

## Resolution

The exporter was updated to:

- Count eligible historical archives.
- Return exit status 3 when no eligible archives exist.
- Reject extracted datasets containing zero records.
- Validate JSONL records before publication.
- Preserve the previous valid export on unsuccessful execution.
- Remove temporary files during cleanup.
- Publish validated exports through atomic file replacement.

## Validation

| Test case | Result |
|---|---|
| No eligible archives | Exit status 3 |
| Empty eligible archive | Exit status 1 |
| Corrupted gzip archive | Exit status 1 |
| Valid compressed archive | Successful extraction |
| Previous export preservation | PASS |
| Temporary file cleanup | PASS |

Failure tests were conducted using isolated fixtures.

The corrected production exporter successfully extracted 322 historical records during regression testing.

## Lessons Learned

- Empty output must not automatically be interpreted as successful processing.
- Existing valid data should be preserved when replacement data fails validation.
- Negative testing is essential for reliable automation.

## Known Limitation

Validation currently evaluates the aggregate extracted dataset. An empty individual archive within an otherwise valid nonempty dataset may not be detected separately.

## Final Result

PASS. Empty and invalid historical exports no longer replace the previous valid export in the tested scenarios.
