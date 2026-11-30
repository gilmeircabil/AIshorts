import os
import subprocess
import unittest
from PIL import Image


class TestRankingVideo(unittest.TestCase):
    def test_builtin_sfx_synthesis_creates_valid_wav(self):
        from ranking_sfx import resolve_sfx_path, BUILTIN_SFX
        cache_dir = "/tmp/test_ranking_sfx"
        for item in BUILTIN_SFX:
            if item["id"] == "none":
                self.assertIsNone(resolve_sfx_path("none", cache_dir))
                continue
            p = resolve_sfx_path(item["id"], cache_dir)
            self.assertIsNotNone(p)
            self.assertTrue(os.path.exists(p))
            self.assertGreater(os.path.getsize(p), 1000)

    def test_render_overlay_png_has_black_top_banner_and_transparent_video_area(self):
        from ranking_video import render_overlay_png
        out_png = "/tmp/test_rank_overlay.png"
        items = [
            {"rank": 1, "label": "Bad timing", "revealed": False},
            {"rank": 2, "label": "Might hurt", "revealed": False},
            {"rank": 3, "label": "Angry", "revealed": True},
            {"rank": 4, "label": "Snapped", "revealed": True},
            {"rank": 5, "label": "Look out", "revealed": True},
        ]
        title = {
            "line1_prefix": "Ranking ", "line1_accent": "Funniest",
            "line2_accent": "Waterpark", "line2_suffix": " Fails",
        }
        render_overlay_png(out_png, title, items, watermark="TestChannel")
        self.assertTrue(os.path.exists(out_png))
        img = Image.open(out_png)
        self.assertEqual(img.size, (1080, 1920))
        # Top banner corner (10, 10) must be opaque black
        r, g, b, a = img.getpixel((10, 10))
        self.assertEqual((r, g, b, a), (0, 0, 0, 255))
        # Middle-right video area (800, 1000) must be fully transparent so clip shows through
        _, _, _, a_vid = img.getpixel((800, 1000))
        self.assertEqual(a_vid, 0)
        os.remove(out_png)

    def test_e2e_render_ranking_video_5_clips_with_sfx(self):
        from ranking_video import render_ranking_video, get_clip_duration
        clip_paths = []
        colors = ["red", "blue", "green", "purple", "orange"]
        for i, c in enumerate(colors):
            p = f"/tmp/test_rclip_{i}.mp4"
            subprocess.run(
                ["ffmpeg", "-y", "-f", "lavfi", "-i", f"color=c={c}:s=360x640:r=24:d=1.2",
                 "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-t", "1.2",
                 "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", p],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True,
            )
            clip_paths.append(p)

        out_path = "output/_test_ranking_final.mp4"
        work_dir = "output/_test_ranking_work"
        clips_spec = [
            {"path": clip_paths[i], "rank": i + 1, "label": f"Clip {i + 1}",
             "sfx_id": "vine_boom" if i == 0 else "bonk", "impact_sec": 0.5}
            for i in range(5)
        ]
        title = {
            "line1_prefix": "Ranking ", "line1_accent": "Funniest",
            "line2_accent": "Waterpark", "line2_suffix": " Fails",
        }
        try:
            ok = render_ranking_video(
                clips_spec, title, out_path, work_dir,
                watermark="TestShort", transition_sfx_id="whoosh",
            )
            self.assertTrue(ok)
            self.assertTrue(os.path.exists(out_path))
            self.assertGreater(os.path.getsize(out_path), 10000)
            dur = get_clip_duration(out_path)
            self.assertGreater(dur, 4.5)
        finally:
            for p in clip_paths + [out_path]:
                if os.path.exists(p):
                    os.remove(p)

    def test_fallback_ai_ranking_without_api_key(self):
        from ranking_video import analyze_and_rank_clips
        p = "/tmp/test_rank_fb.mp4"
        subprocess.run(
            ["ffmpeg", "-y", "-f", "lavfi", "-i", "color=c=blue:s=320x480:r=10:d=1.0",
             "-c:v", "libx264", "-pix_fmt", "yuv420p", p],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True,
        )
        try:
            res = analyze_and_rank_clips([p, p], api_key="")
            self.assertIn("title", res)
            self.assertEqual(len(res["clips"]), 2)
            self.assertEqual({c["rank"] for c in res["clips"]}, {1, 2})
        finally:
            if os.path.exists(p):
                os.remove(p)

    def test_extract_top_moments_from_long_video_splits_into_5_clips(self):
        from ranking_video import extract_top_moments_from_long_video, get_clip_duration
        long_path = "/tmp/test_long_funny.mp4"
        work_dir = "/tmp/test_long_split_work"
        # Create a 25-second test video
        subprocess.run(
            ["ffmpeg", "-y", "-f", "lavfi", "-i", "testsrc=size=320x480:rate=10:duration=25",
             "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-t", "25",
             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", long_path],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True,
        )
        try:
            res = extract_top_moments_from_long_video(long_path, work_dir, count=5, api_key="")
            self.assertIn("title", res)
            self.assertEqual(len(res["clips"]), 5)
            self.assertEqual({c["rank"] for c in res["clips"]}, {1, 2, 3, 4, 5})
            for c in res["clips"]:
                self.assertTrue(os.path.exists(c["path"]))
                d = c["end_sec"] - c["start_sec"]
                self.assertGreaterEqual(d, 1.5)
                self.assertLessEqual(d, 15.5)
                # Source duration should remain full 25s so user can extend start/end freely
                self.assertGreaterEqual(c["duration"], 24.0)
        finally:
            if os.path.exists(long_path):
                os.remove(long_path)

    def test_library_sfx_folder_listing_and_resolution(self):
        from ranking_sfx import list_available_sfx, resolve_sfx_path
        lib_dir = "/tmp/test_sfx_lib"
        os.makedirs(lib_dir, exist_ok=True)
        sample = os.path.join(lib_dir, "01 - Oof.mp3")
        with open(sample, "wb") as f:
            f.write(b"ID3test")
        try:
            items = list_available_sfx(library_dir=lib_dir)
            ids = [x["id"] for x in items]
            self.assertIn("01 - Oof.mp3", ids)
            self.assertEqual(items[0]["id"], "01 - Oof.mp3")
            resolved = resolve_sfx_path("01 - Oof.mp3", "/tmp/test_sfx_cache", library_dir=lib_dir)
            self.assertEqual(resolved, sample)
        finally:
            if os.path.exists(sample):
                os.remove(sample)

    def test_detect_scene_segments_finds_complete_clips(self):
        from ranking_video import detect_scene_segments
        # Build a 16s video with 4 distinct scene cuts (0-4s, 4-8s, 8-12s, 12-16s)
        p = "/tmp/test_scenes.mp4"
        cmd = [
            "ffmpeg", "-y",
            "-f", "lavfi", "-i", "testsrc=size=320x240:rate=10:duration=4",
            "-f", "lavfi", "-i", "color=c=red:size=320x240:rate=10:duration=4",
            "-f", "lavfi", "-i", "smptebars=size=320x240:rate=10:duration=4",
            "-f", "lavfi", "-i", "color=c=blue:size=320x240:rate=10:duration=4",
            "-filter_complex", "[0:v][1:v][2:v][3:v]concat=n=4:v=1:a=0[v]",
            "-map", "[v]", "-c:v", "libx264", "-pix_fmt", "yuv420p", p,
        ]
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        try:
            segs = detect_scene_segments(p)
            self.assertEqual(len(segs), 4, f"Expected 4 exact scenes, got {segs}")
            # First scene should end right around 4.0s (with 0.08s anti-bleed inset)
            self.assertAlmostEqual(segs[0][1], 3.92, delta=0.3)
        finally:
            if os.path.exists(p):
                os.remove(p)

    def test_analyze_preserves_full_clip_up_to_20s(self):
        from ranking_video import analyze_and_rank_clips
        p = "/tmp/test_14s_clip.mp4"
        subprocess.run(
            ["ffmpeg", "-y", "-f", "lavfi", "-i", "color=c=green:s=320x480:r=10:d=14",
             "-c:v", "libx264", "-pix_fmt", "yuv420p", p],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True,
        )
        try:
            res = analyze_and_rank_clips([p, p], api_key="")
            for c in res["clips"]:
                self.assertGreaterEqual(c["end_sec"], 13.5, "14s clip should not be cut short at 8s")
        finally:
            if os.path.exists(p):
                os.remove(p)

    def test_score_scene_activity_filters_static_cards(self):
        from ranking_video import _score_scene_activity
        p = "/tmp/test_activity.mp4"
        cmd = [
            "ffmpeg", "-y",
            "-f", "lavfi", "-i", "color=c=black:size=320x240:rate=10:duration=4",
            "-f", "lavfi", "-i", "testsrc=size=320x240:rate=10:duration=4",
            "-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0[v]",
            "-map", "[v]", "-c:v", "libx264", "-pix_fmt", "yuv420p", p,
        ]
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        try:
            static_score = _score_scene_activity(p, 0.0, 4.0)
            active_score = _score_scene_activity(p, 4.0, 8.0)
            self.assertGreater(active_score, static_score + 5.0)
        finally:
            if os.path.exists(p):
                os.remove(p)

    def test_extract_top_moments_respects_source_start_end_range(self):
        from ranking_video import extract_top_moments_from_long_video, get_clip_duration
        p = "/tmp/test_range_25s.mp4"
        work = "/tmp/test_range_work"
        subprocess.run(
            ["ffmpeg", "-y", "-f", "lavfi", "-i", "testsrc=size=320x240:rate=10:duration=25",
             "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-t", "25",
             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", p],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True,
        )
        try:
            res = extract_top_moments_from_long_video(
                p, work, count=5, api_key="", source_start=5.0, source_end=18.0
            )
            self.assertEqual(len(res["clips"]), 5)
            total_extracted = sum(c["end_sec"] - c["start_sec"] for c in res["clips"])
            self.assertLessEqual(total_extracted, 14.5, "Extracted clips should stay within the 13s selected window")
        finally:
            if os.path.exists(p):
                os.remove(p)

    def test_build_post_copy_generates_title_and_hashtags(self):
        from ranking_video import build_post_copy
        title = {
            "line1_prefix": "Ranking ", "line1_accent": "Funniest",
            "line2_accent": "Waterpark", "line2_suffix": " Fails",
        }
        clips = [{"rank": 1, "label": "Bad timing 🤣"}, {"rank": 2, "label": "Snapped 😱"}]
        copy = build_post_copy(title, clips)
        self.assertIn("Waterpark Fails", copy["post_title"])
        self.assertIn("#shorts", copy["post_caption"])
        self.assertIn("#waterpark", copy["post_caption"])


if __name__ == "__main__":
    unittest.main()
