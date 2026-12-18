# SG-ISSUE-004 — Historical Archive Extraction Failure

## Status

Resolved and validated.

## Affected Component

`infrastructure/scripts/export-wazuh-archives.sh`

## Problem

The historical archive exporter initially produced an empty output despite eligible Wazuh historical alert archives being available.

The extraction command appeared to complete successfully without returning the expected alert records.

## Root Cause

The exporter supplied a Bash script to the Wazuh manager container through standard input.

However, the Docker exec command did not include the interactive stdin option `-i`.

Consequently, the container did not receive the intended extraction script.

## Resolution

The Docker exec invocation was corrected to include `-i`.

The corrected command structure was:

```bash
docker exec -i --user wazuh "$CONTAINER" bash -s -- "$START_DATE"
```

This allowed the containerized Bash process to receive and execute the extraction script.

## Validation

- Historical archive extraction returned 322 expected records.
- Export checksum matched the independently captured baseline.
- All historical records were matched against the database.
- Subsequent compressed archive extraction tests passed.

## Security Considerations

The extraction process runs under the Wazuh container user.

Host-level Docker access remains privileged and is restricted to the exporter service.

## Lessons Learned

- Docker exec requires the appropriate stdin option when receiving scripts through standard input.
- A successful process exit does not necessarily prove successful data extraction.
- Record counts and checksums provide additional validation beyond exit codes.

## Final Result

PASS. Historical archive extraction was restored and validated.
