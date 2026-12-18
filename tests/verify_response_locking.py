"""Verify exclusive response execution locking."""

import tempfile
import unittest

from pathlib import Path

from response.locking import (
    response_lock,
    ResponseLockError,
)


class ResponseLockTests(unittest.TestCase):

    def setUp(self):

        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.lock_path = (
            Path(self.temp.name) / "response.lock"
        )

    def test_exclusive_lock(self):

        with response_lock(self.lock_path):

            with self.assertRaises(ResponseLockError):

                with response_lock(self.lock_path):
                    self.fail("Concurrent lock acquired")

    def test_lock_released_after_completion(self):

        with response_lock(self.lock_path):
            self.assertTrue(self.lock_path.is_file())

        with response_lock(self.lock_path):
            self.assertTrue(self.lock_path.is_file())

    def test_lock_released_after_exception(self):

        with self.assertRaises(ValueError):

            with response_lock(self.lock_path):
                raise ValueError("Simulated failure")

        with response_lock(self.lock_path):
            self.assertTrue(self.lock_path.is_file())


if __name__ == "__main__":
    unittest.main(verbosity=2)
