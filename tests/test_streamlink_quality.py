"""A quality name the platform does not expose records the best stream instead of failing.

streamlink takes a comma-separated fallback list on its STREAM argument
("720p,480p,best" in its own docs). TikTok's renditions are named
``h264_origin`` / ``h264_hd`` / ``h264_sd`` / ``h264_ld``, so for TikTok the
generic names are mapped onto those tiers — otherwise every chain resolves to
origin, the full source bitrate.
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
            "https://kick.com/someone", "out.ts", "480p", "kick",
            None, False, False,
        )
        self.assertIn("480p,best", cmd)

    def test_the_kick_fallback_command_carries_it_too(self):
        cmd = build_recording_command_streamlink_kick(
            "https://kick.com/someone", "out.ts", "480p", False, False,
        )
        self.assertIn("480p,best", cmd)


class TikTokQualityMappingTests(unittest.TestCase):
    """TikTok's tiers: origin ≫ hd > sd > ld — map the generic names onto them."""

    def test_480p_selects_the_small_renditions_first(self):
        self.assertEqual(
            streamlink_stream_arg("480p", platform="tiktok"),
            "h264_sd,h264_ld,h264_hd,best",
        )

    def test_720p_selects_hd_then_sd(self):
        self.assertEqual(
            streamlink_stream_arg("720p", platform="tiktok"),
            "h264_hd,h264_sd,best",
        )

    def test_720p60_selects_the_60fps_tier(self):
        self.assertEqual(
            streamlink_stream_arg("720p60", platform="tiktok"),
            "h264_hd_60,h264_hd,best",
        )

    def test_best_and_worst_pass_through(self):
        self.assertEqual(streamlink_stream_arg("best", platform="tiktok"), "best")
        self.assertEqual(streamlink_stream_arg("worst", platform="tiktok"), "worst")

    def test_unknown_names_keep_the_generic_chain(self):
        self.assertEqual(streamlink_stream_arg("1080p", platform="tiktok"), "1080p,best")

    def test_the_recording_command_carries_the_tiktok_chain(self):
        cmd = build_recording_command_streamlink(
            "https://www.tiktok.com/@someone/live", "out.ts", "480p", "tiktok",
            None, False, False,
        )
        self.assertIn("h264_sd,h264_ld,h264_hd,best", cmd)
        self.assertNotIn("480p,best", cmd)

    def test_other_platforms_keep_the_generic_chain_in_the_command(self):
        cmd = build_recording_command_streamlink(
            "https://www.twitch.tv/someone", "out.ts", "480p", "twitch",
            None, False, False,
        )
        self.assertIn("480p,best", cmd)


if __name__ == "__main__":
    unittest.main()
