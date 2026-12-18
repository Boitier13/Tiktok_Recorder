"""One copy of every recording: a finished raw is deleted, not parked.

``process_finished_raw`` used to move the raw ``.ts`` into PendingDeletion
after a successful remux, where it sat next to the finished MP4 for
``auto_purge_days`` (7 by default) — two full copies of every recording for a
week. The raw is now deleted the moment the MP4 is verified; only a file
Windows still holds open falls back to the move.
"""

import contextlib
import datetime
import os
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from msr import worker as worker_mod  # noqa: E402


class SingleCopyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.raw = os.path.join(self.tmp.name, "rec.ts")
        with open(self.raw, "wb") as f:
            f.write(b"x" * 1024)
        self.mp4 = os.path.join(self.tmp.name, "rec.mp4")
        self.pending = os.path.join(self.tmp.name, "PendingDeletion")
        os.makedirs(self.pending, exist_ok=True)

    def _run(self, extra_patches=()):
        patches = [
            mock.patch.object(worker_mod, "remux_to_mp4", return_value=(True, 2048, None)),
            mock.patch.object(worker_mod, "_log_audio_track"),
            mock.patch.object(worker_mod.time, "sleep"),
            *extra_patches,
        ]
        with contextlib.ExitStack() as stack:
            for patch in patches:
                stack.enter_context(patch)
            return worker_mod.process_finished_raw(
                self.raw, self.mp4, self.pending, "ffmpeg",
                mock.Mock(), 60, "user", "tiktok",
                datetime.datetime.now().astimezone(), 60.0,
                "title", landscape="off",
            )

    def test_successful_remux_deletes_the_raw(self):
        success, size, err = self._run()
        self.assertTrue(success, err)
        self.assertEqual(size, 2048)
        self.assertFalse(
            os.path.exists(self.raw),
            "the raw must be deleted after a verified remux — one copy only",
        )
        self.assertEqual(
            os.listdir(self.pending), [],
            "nothing may be parked in PendingDeletion on the happy path",
        )

    def test_already_missing_raw_still_succeeds(self):
        os.remove(self.raw)
        success, _size, err = self._run()
        self.assertTrue(success, err)

    def test_locked_raw_falls_back_to_pending_deletion(self):
        real_remove = os.remove

        def locked(path, *args, **kwargs):
            if path == self.raw:
                raise PermissionError(13, "locked", path)
            return real_remove(path, *args, **kwargs)

        success, _size, err = self._run(
            extra_patches=[mock.patch.object(worker_mod.os, "remove", side_effect=locked)],
        )
        self.assertTrue(success, err)
        self.assertFalse(os.path.exists(self.raw))
        self.assertTrue(
            os.path.exists(os.path.join(self.pending, "rec.ts")),
            "a file Windows keeps locked falls back to PendingDeletion",
        )


if __name__ == "__main__":
    unittest.main()
