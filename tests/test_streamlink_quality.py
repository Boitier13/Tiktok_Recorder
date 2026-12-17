"""A quality name the platform does not expose records the best stream instead of failing.

streamlink takes a comma-separated fallback list on its STREAM argument
("720p,480p,best" in its own docs), which is what makes names like ``480p``
usable on TikTok, whose streams are named ``h264_origin`` and friends.
"""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from msr.platforms import (  # noqa: E402
    build_recording_command_streamlink,
    build_recording_command_streamlink_kick,
    streamlink_stream_arg,
)


class StreamlinkStreamArgTests(unittest.TestCase):
    def test_a_specific_quality_falls_back_to_best(self):
        self.assertEqual(streamlink_stream_arg("480p"), "480p,best")
        self.assertEqual(streamlink_stream_arg("720p60"), "720p60,best")

    def test_best_and_worst_need_no_fallback(self):
        self.assertEqual(streamlink_stream_arg("best"), "best")
        self.assertEqual(streamlink_stream_arg("worst"), "worst")
        self.assertEqual(streamlink_stream_arg(None), "best")

    def test_an_existing_fallback_list_keeps_its_order(self):
        self.assertEqual(streamlink_stream_arg("720p,480p"), "720p,480p,best")

    def test_the_recording_command_carries_the_fallback(self):
        cmd = build_recording_command_streamlink(
            "https://www.tiktok.com/@someone/live", "out.ts", "480p", "tiktok",
            None, False, False,
        )
        self.assertIn("480p,best", cmd)

    def test_the_kick_fallback_command_carries_it_too(self):
        cmd = build_recording_command_streamlink_kick(
            "https://kick.com/someone", "out.ts", "480p", False, False,
        )
        self.assertIn("480p,best", cmd)


if __name__ == "__main__":
    unittest.main()
