"""Export SentinelGuard reports to private local files."""

import os
import re
import stat

from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from reporting.renderers import (
    render_markdown,
    render_html,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]

DEFAULT_REPORT_DIR = (
    PROJECT_ROOT / "data" / "reports"
)


class ReportExportError(RuntimeError):
    """Raised when a report cannot be exported safely."""


def export_report(
    report,
    output_format,
    output_dir=DEFAULT_REPORT_DIR,
):
    """Export a report without overwriting existing files."""

    renderers = {
        "markdown": (render_markdown, "md"),
        "html": (render_html, "html"),
    }

    if output_format not in renderers:
        raise ReportExportError(
            "Unsupported report format"
        )

    fingerprint = report["fingerprint"]

    if not isinstance(fingerprint, str) or not re.fullmatch(
        r"[0-9a-f]{64}", fingerprint
    ):
        raise ReportExportError(
            "Invalid report fingerprint"
        )

    output_dir = Path(output_dir)

    output_dir.mkdir(
        mode=0o700,
        parents=True,
        exist_ok=True,
    )

    renderer, extension = renderers[output_format]

    content = renderer(report).encode("utf-8")

    timestamp = datetime.now(
        timezone.utc
    ).strftime("%Y%m%dT%H%M%S%fZ")

    filename = (
        f"SG-INC-{fingerprint[:12]}-"
        f"{timestamp}-{uuid4().hex[:8]}.{extension}"
    )

    directory_fd = os.open(
        output_dir,
        os.O_RDONLY
        | os.O_DIRECTORY
        | os.O_NOFOLLOW
        | os.O_CLOEXEC,
    )

    try:
        directory_stat = os.fstat(directory_fd)

        if directory_stat.st_uid != os.getuid():
            raise ReportExportError(
                "Report directory has an unexpected owner"
            )

        if stat.S_IMODE(directory_stat.st_mode) != 0o700:
            raise ReportExportError(
                "Report directory must have 0700 permissions"
            )

        fd = os.open(
            filename,
            os.O_WRONLY
            | os.O_CREAT
            | os.O_EXCL
            | os.O_NOFOLLOW
            | os.O_CLOEXEC,
            0o600,
            dir_fd=directory_fd,
        )

        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(content)
                handle.flush()
                os.fsync(handle.fileno())

        except BaseException:
            os.unlink(
                filename,
                dir_fd=directory_fd,
            )
            raise

    finally:
        os.close(directory_fd)

    return output_dir / filename
