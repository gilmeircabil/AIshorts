import os
import time
import unittest


class TestVideoDownloader(unittest.TestCase):
    def test_detect_platform_yt_ig_tiktok(self):
        from video_downloader import detect_platform
        self.assertEqual(detect_platform("https://www.youtube.com/watch?v=abc123"), "youtube")
        self.assertEqual(detect_platform("https://youtu.be/abc123"), "youtube")
        self.assertEqual(detect_platform("https://youtube.com/shorts/xyz"), "youtube")
        self.assertEqual(detect_platform("https://www.instagram.com/reel/Cx123/"), "instagram")
        self.assertEqual(detect_platform("https://www.tiktok.com/@user/video/123456"), "tiktok")
        self.assertEqual(detect_platform("https://vm.tiktok.com/ZM8abc/"), "tiktok")
        self.assertIsNone(detect_platform("ftp://evil.local/file"))
        self.assertIsNone(detect_platform("http://127.0.0.1:8000/secret"))

    def test_format_selector_for_qualities(self):
        from video_downloader import get_ydl_format_opts
        best = get_ydl_format_opts("best_1080")
        self.assertIn("1080", best["format"])
        self.assertEqual(best["merge_output_format"], "mp4")

        hd720 = get_ydl_format_opts("mp4_720")
        self.assertIn("720", hd720["format"])
        self.assertEqual(hd720["merge_output_format"], "mp4")

        mp3 = get_ydl_format_opts("audio_mp3")
        self.assertEqual(mp3["format"], "bestaudio/best")
        self.assertTrue(any(p.get("key") == "FFmpegExtractAudio" for p in mp3.get("postprocessors", [])))

    def test_cleanup_expired_downloads(self):
        from video_downloader import cleanup_old_downloads
        d = "/tmp/test_dl_cleanup"
        old_dir = os.path.join(d, "old_job")
        new_dir = os.path.join(d, "new_job")
        os.makedirs(old_dir, exist_ok=True)
        os.makedirs(new_dir, exist_ok=True)
        old_ts = time.time() - 7200
        os.utime(old_dir, (old_ts, old_ts))
        try:
            removed = cleanup_old_downloads(d, max_age_seconds=1800)
            self.assertGreaterEqual(removed, 1)
            self.assertFalse(os.path.exists(old_dir))
            self.assertTrue(os.path.exists(new_dir))
        finally:
            if os.path.exists(new_dir):
                os.rmdir(new_dir)
            if os.path.exists(d):
                os.rmdir(d)


if __name__ == "__main__":
    unittest.main()
