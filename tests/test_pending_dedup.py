"""Startup purge reclaims legacy parked duplicates immediately.

Pre-single-copy builds moved every raw .ts into PendingDeletion after the
remux, leaving two full copies of each recording on disk for
``auto_purge_days``. The purge now removes a parked file the moment its
finished copy exists in Processed, regardless of age — no manual cleanup.
"""

import logging
import os
import sys
import tempfile
import time
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from msr.recorder import purge_old_pending_files  # noqa: E402


class PendingDedupTests(unittest.TestCase):
    def _root(self, tmp):
        root = os.path.join(tmp, "MSR")
        for name in ("Recorded", "Processed", "PendingDeletion"):
            os.makedirs(os.path.join(root, name))
        return root

    @staticmethod
    def _write(path, data=b"v"):
        with open(path, "wb") as fh:
            fh.write(data)

    def test_parked_raw_with_finished_mp4_is_purged_immediately(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(tmp)
            self._write(os.path.join(root, "Processed", "a.mp4"))
            parked = os.path.join(root, "PendingDeletion", "a.ts")
            self._write(parked)  # fresh file: age alone would retain it

            deleted = purge_old_pending_files(root, 7, logging.getLogger("test"))

            self.assertEqual(deleted, 1)
            self.assertFalse(os.path.exists(parked))
            self.assertTrue(os.path.exists(os.path.join(root, "Processed", "a.mp4")))

    def test_parked_raw_with_finished_ts_is_purged_immediately(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(tmp)
            self._write(os.path.join(root, "Processed", "b.ts"))
            parked = os.path.join(root, "PendingDeletion", "b.ts")
            self._write(parked)

            deleted = purge_old_pending_files(root, 7, logging.getLogger("test"))

            self.assertEqual(deleted, 1)
            self.assertFalse(os.path.exists(parked))

    def test_fresh_parked_file_without_copy_is_retained(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(tmp)
            parked = os.path.join(root, "PendingDeletion", "c.ts")
            self._write(parked)

            deleted = purge_old_pending_files(root, 7, logging.getLogger("test"))

            self.assertEqual(deleted, 0)
            self.assertTrue(os.path.exists(parked))

    def test_old_parked_file_without_copy_is_purged_by_age(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(tmp)
            parked = os.path.join(root, "PendingDeletion", "d.ts")
            self._write(parked)
            old = time.time() - 10 * 86400
            real_stat = os.stat

            def old_stat(path, *args, **kwargs):
                st = real_stat(path, *args, **kwargs)
                vals = list(st)[:10]
                vals[8] = int(old)  # mtime
                vals[9] = int(old)  # ctime (Windows: the move time)
                return os.stat_result(vals)

            with mock.patch.object(os, "stat", old_stat):
                deleted = purge_old_pending_files(root, 7, logging.getLogger("test"))

            self.assertEqual(deleted, 1)
            self.assertFalse(os.path.exists(parked))

    def test_zero_days_disables_the_purge_entirely(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(tmp)
            self._write(os.path.join(root, "Processed", "e.mp4"))
            parked = os.path.join(root, "PendingDeletion", "e.ts")
            self._write(parked)

            deleted = purge_old_pending_files(root, 0, logging.getLogger("test"))

            self.assertEqual(deleted, 0)
            self.assertTrue(os.path.exists(parked))


if __name__ == "__main__":
    unittest.main()
