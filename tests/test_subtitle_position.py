import os
import unittest
from subtitles import generate_ass, burn_subtitles, SAFE_MARGIN_V

class TestSubtitlePosition(unittest.TestCase):
    def test_generate_ass_custom_margin_v(self):
        transcript = {
            "segments": [{
                "start": 0.0,
                "end": 2.0,
                "text": "Hello world",
                "words": [
                    {"word": " Hello", "start": 0.0, "end": 1.0},
                    {"word": " world", "start": 1.0, "end": 2.0},
                ]
            }]
        }
        out_path = "/tmp/test_custom_pos.ass"
        custom_margin = 120
        res = generate_ass(transcript, 0.0, 2.0, out_path, margin_v=custom_margin)
        self.assertTrue(res)
        with open(out_path, "r", encoding="utf-8-sig") as f:
            content = f.read()
        # Custom margin should set ass_alignment=2 and MarginV=120
        self.assertIn(f",2,10,10,{custom_margin},1", content)
        if os.path.exists(out_path):
            os.remove(out_path)

    def test_subtitles_filter_custom_margin(self):
        from subtitles import subtitles_filter
        vf = subtitles_filter("test.srt", margin_v=180)
        self.assertIn("MarginV=180", vf)
        self.assertIn("Alignment=2", vf)

    def test_generate_ass_high_margin_v(self):
        transcript = {
            "segments": [{
                "start": 0.0,
                "end": 2.0,
                "text": "Hello world",
                "words": [
                    {"word": " Hello", "start": 0.0, "end": 1.0},
                    {"word": " world", "start": 1.0, "end": 2.0},
                ]
            }]
        }
        out_path = "/tmp/test_high_margin.ass"
        custom_margin = 250
        res = generate_ass(transcript, 0.0, 2.0, out_path, margin_v=custom_margin)
        self.assertTrue(res)
        with open(out_path, "r", encoding="utf-8-sig") as f:
            content = f.read()
        self.assertIn(f",2,10,10,{custom_margin},1", content)
        if os.path.exists(out_path):
            os.remove(out_path)

    def test_subtitles_filter_custom_margin(self):
        from subtitles import subtitles_filter
        vf = subtitles_filter("test.srt", margin_v=180)
        self.assertIn("MarginV=180", vf)
        self.assertIn("Alignment=2", vf)

if __name__ == "__main__":
    unittest.main()
