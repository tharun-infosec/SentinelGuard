"""Verify SentinelGuard report exporter safeguards."""

import stat
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch
from datetime import datetime, timezone
from uuid import UUID

from reporting.exporter import (
    export_report,
    ReportExportError,
)


class ReportExporterTests(unittest.TestCase):

    def setUp(self):

        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.directory = Path(self.temp.name)

        self.report = {
            "title": "SentinelGuard Test Report",
            "version": "1.0.0",
            "generated_at": "2026-12-06T00:00:00Z",
            "fingerprint": "a" * 64,
            "alert_id": "test-alert",
            "sections": [
                {
                    "title": "Test Section",
                    "fields": [
                        ("Description", "Authorized test"),
                    ],
                },
            ],
        }

    def test_valid_export(self):

        path = export_report(
            self.report,
            "html",
            self.directory,
        )

        self.assertTrue(path.is_file())
        self.assertGreater(path.stat().st_size, 0)

        self.assertEqual(
            stat.S_IMODE(path.stat().st_mode),
            0o600,
        )

    def test_unsupported_format(self):

        with self.assertRaises(ReportExportError):

            export_report(
                self.report,
                "exe",
                self.directory,
            )

        self.assertEqual(
            list(self.directory.iterdir()), []
        )

    def test_invalid_fingerprint(self):

        self.report["fingerprint"] = "invalid"

        with self.assertRaises(ReportExportError):

            export_report(
                self.report,
                "html",
                self.directory,
            )

    def test_path_traversal_fingerprint(self):

        self.report["fingerprint"] = "../../outside"

        with self.assertRaises(ReportExportError):

            export_report(
                self.report,
                "html",
                self.directory,
            )

        self.assertEqual(
            list(self.directory.iterdir()), []
        )

    def test_insecure_directory_permissions(self):

        self.directory.chmod(0o755)

        with self.assertRaises(ReportExportError):

            export_report(
                self.report,
                "html",
                self.directory,
            )

        self.assertEqual(
            list(self.directory.iterdir()), []
        )

    def test_symlink_directory_rejected(self):

        target = self.directory / "target"
        target.mkdir(mode=0o700)

        link = self.directory / "link"
        link.symlink_to(
            target,
            target_is_directory=True,
        )

        with self.assertRaises(OSError):

            export_report(
                self.report,
                "html",
                link,
            )

        self.assertEqual(
            list(target.iterdir()), []
        )

    def test_existing_file_not_overwritten(self):

        fixed_time = datetime(
            2026, 12, 6,
            tzinfo=timezone.utc,
        )

        fixed_uuid = UUID(int=1)

        with patch(
            "reporting.exporter.datetime"
        ) as clock, patch(
            "reporting.exporter.uuid4",
            return_value=fixed_uuid,
        ):

            clock.now.return_value = fixed_time

            path = export_report(
                self.report,
                "html",
                self.directory,
            )

            original = path.read_bytes()

            self.report["title"] = "Changed report"

            with self.assertRaises(FileExistsError):

                export_report(
                    self.report,
                    "html",
                    self.directory,
                )

            self.assertEqual(
                path.read_bytes(),
                original,
            )

    def test_failed_write_cleanup(self):

        with patch(
            "reporting.exporter.os.fsync",
            side_effect=OSError(
                "Simulated storage failure"
            ),
        ):

            with self.assertRaises(OSError):

                export_report(
                    self.report,
                    "html",
                    self.directory,
                )

        self.assertEqual(
            list(self.directory.iterdir()), []
        )

    def test_unique_exports(self):

        first = export_report(
            self.report,
            "markdown",
            self.directory,
        )

        second = export_report(
            self.report,
            "markdown",
            self.directory,
        )

        self.assertNotEqual(first, second)
        self.assertTrue(first.exists())
        self.assertTrue(second.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
