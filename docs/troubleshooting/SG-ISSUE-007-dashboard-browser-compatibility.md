# SG-ISSUE-007 — Dashboard Browser Compatibility

## Issue Summary

- Component: SentinelGuard SOC Dashboard
- Date: 2026-12-06
- Status: Workaround validated
- Impact: Dashboard unavailable in the affected browser

## Environment

| Component | Version |
|---|---|
| Operating system | Kali Linux |
| Python | 3.13.3 |
| Streamlit | 1.68.0 |
| Firefox ESR | 128.10.1 |
| Chromium | 136.0.7103.113 |

## Observed Symptoms

The Streamlit dashboard server started successfully,
but Firefox displayed a blank dashboard page.

The browser developer console reported a JavaScript
error involving:

`e.keys().toArray is not a function`

The Streamlit health endpoint remained accessible.

## Diagnostic Process

1. Verified that the Streamlit process was running.
2. Checked the local listening address and port.
3. Verified the Streamlit health endpoint.
4. Inspected the browser developer console.
5. Tested the dashboard using Chromium.
6. Restarted the Streamlit server and verified
   dashboard rendering in Chromium.

## Root Cause Assessment

The observed JavaScript error indicated a likely
compatibility issue between the dashboard frontend
and the installed Firefox ESR version.

The successful Chromium test supported this
assessment.

The exact upstream dependency responsible for the
JavaScript error was not independently isolated.

## Resolution

Chromium was used as the validated browser for
the SentinelGuard dashboard.

No Python dependency downgrade or browser security
configuration changes were required.

## Verification

The following functionality was successfully
validated using Chromium:

- Security overview and KPI metrics.
- Priority and category visualizations.
- Historical alert timeline.
- Alert filtering and searching.
- Investigation details.
- Controlled investigation status updates.
- Persistent investigation history.
- Empty search result handling.

## Security Considerations

The dashboard remained bound to the local loopback
address, 127.0.0.1:8501.

Browser security controls were not disabled to
work around the issue.

## Lessons Learned

A healthy backend service does not guarantee
successful frontend rendering.

Troubleshooting should distinguish between:

- Backend service availability.
- Network connectivity.
- Browser compatibility.
- Frontend JavaScript execution.
- Application data access.

## Future Improvements

- Test against additional supported browser versions.
- Document minimum browser requirements.
- Introduce automated browser-level smoke tests.

## Final Status

The dashboard is operational using Chromium.

The Firefox compatibility issue was worked around,
not permanently fixed within Firefox.
