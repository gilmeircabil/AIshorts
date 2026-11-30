from camera_inset import (
    INSET_ASPECT,
    inset_box,
    inset_filtergraph,
    is_cornered,
    nearest_corner,
    usable,
)

HD = (1920, 1080)


class TestNearestCorner:
    def test_reads_the_quadrant(self):
        assert nearest_corner([10, 10, 100, 100], *HD) == ("left", "top")
        assert nearest_corner([1800, 980, 100, 100], *HD) == ("right", "bottom")
        assert nearest_corner([1800, 10, 100, 100], *HD) == ("right", "top")
        assert nearest_corner([10, 980, 100, 100], *HD) == ("left", "bottom")


class TestIsCornered:
    def test_small_subject_against_an_edge_qualifies(self):
        # A webcam pinned to the bottom-right: the exact case YOLO reports as a
        # short, wide upper-body box.
        assert is_cornered([1500, 900, 350, 120], *HD)

    def test_a_presenter_filling_the_shot_is_rejected(self):
        assert not is_cornered([600, 100, 700, 900], *HD)

    def test_a_small_but_centred_subject_is_rejected(self):
        assert not is_cornered([900, 500, 150, 100], *HD)

    def test_box_not_touching_the_bottom_still_counts(self):
        # Measured failure: an inset pinned to the right edge sat 18% clear of
        # the bottom because the detector stopped at the chest. Requiring two
        # edges threw it away.
        assert is_cornered([991 * 1.5, 502 * 1.5, 246 * 1.5, 86 * 1.5], *HD)

    def test_a_tall_subject_is_never_an_inset(self):
        assert not is_cornered([1700, 100, 200, 800], *HD)


class TestInsetBox:
    def test_box_stays_inside_the_frame(self):
        for box in ([0, 980, 200, 100], [1800, 0, 120, 120],
                    [1850, 1000, 70, 80]):
            x, y, w, h = inset_box(box, *HD)
            assert 0 <= x and x + w <= 1920
            assert 0 <= y and y + h <= 1080

    def test_bottom_anchored_inset_reaches_the_bottom_edge(self):
        # The head sits above the detection, so the box must extend upward
        # while staying pinned to the edge the inset actually touches.
        x, y, w, h = inset_box([1500, 950, 300, 100], *HD)
        assert y + h == 1080
        assert y < 950

    def test_height_follows_the_16_9_assumption(self):
        # A wide, flat torso detection must still yield a webcam-shaped box.
        _x, _y, w, h = inset_box([1000, 800, 300, 80], *HD)
        assert h >= w / INSET_ASPECT - 1

    def test_box_grows_around_the_subject(self):
        x, y, w, h = inset_box([1600, 900, 200, 120], *HD)
        assert w >= 200 and h >= 120


class TestFaceDetections:
    """A face box grown like a torso gave a box that started below the
    forehead (Excel walkthrough, 17-oct-2026)."""

    def test_a_face_in_the_corner_keeps_the_whole_head(self):
        face = [1054, 497, 128, 128]          # measured, 1280x720
        x, y, w, h = inset_box(face, 1280, 720, face=True)
        assert y <= 497 - 0.3 * 128
        assert y + h == 720
        assert w >= 3 * 128 - 1

    def test_a_face_box_gives_a_webcam_shaped_box(self):
        _x, _y, w, h = inset_box([1088, 458, 96, 96], 1280, 720, face=True)
        assert abs(w / h - INSET_ASPECT) < 0.05

    def test_face_and_body_detections_agree(self):
        # Same webcam, one sample found the face and the next only the body:
        # the boxes must land on the same inset for stable_box to agree.
        by_face = inset_box([77, 845, 125, 125], 1920, 1080, face=True)
        by_body = inset_box([0, 838, 231, 96], 1920, 1080)
        cx = lambda b: b[0] + b[2] / 2.0
        assert abs(cx(by_face) - cx(by_body)) <= 1920 * 0.05


class TestUsable:
    def test_rejects_a_speck(self):
        assert not usable((0, 0, 40, 20), 1080)

    def test_rejects_something_that_fills_the_frame(self):
        assert not usable((0, 0, 1920, 900), 1080)

    def test_accepts_a_normal_webcam(self):
        assert usable((1500, 850, 350, 200), 1080)


class TestInsetFiltergraph:
    def test_graph_places_screen_and_camera(self):
        graph = inset_filtergraph(1920, 1080, 1080, 1920, (1500, 880, 350, 200))
        assert "split=3" in graph
        assert "[screen]" in graph and "[cam]" in graph
        assert graph.endswith("[v]")

    def test_screen_band_is_never_cropped(self):
        # The whole point: a game HUD or a desktop keeps its edges.
        graph = inset_filtergraph(1920, 1080, 1080, 1920, (1500, 880, 350, 200))
        screen = graph.split("[sa]")[-1].split("[screen]")[0]
        assert "crop" not in screen
        assert "scale=1080:608" in screen

    def test_camera_band_keeps_the_inset_aspect(self):
        # A 16:9 inset must not be stretched into a wider band; that shows up
        # instantly on a face.
        graph = inset_filtergraph(1920, 1080, 1080, 1920, (1500, 880, 356, 200))
        cam = graph.split("[ca]")[-1].split("[cam]")[0]
        crop_w = int(cam.split("w=")[1].split(":")[0])
        crop_h = int(cam.split("h=")[1].split(":")[0])
        band_h = int(cam.split("scale=1080:")[1].split("[")[0])
        assert abs((crop_w / crop_h) - (1080 / band_h)) < 0.05

    def test_camera_band_is_capped(self):
        # A near-square inset would otherwise claim most of the frame.
        graph = inset_filtergraph(1920, 1080, 1080, 1920, (1500, 700, 300, 290))
        band_h = int(graph.split("[cam]")[0].split("scale=1080:")[-1])
        assert band_h <= 1920 * 0.40 + 2

    def test_crop_coordinates_stay_inside_the_source(self):
        graph = inset_filtergraph(1920, 1080, 1080, 1920, (1850, 1000, 70, 80))
        cam = graph.split("[ca]")[-1].split("[cam]")[0]
        x = int(cam.split("x=")[1].split(":")[0])
        w = int(cam.split("w=")[1].split(":")[0])
        assert x >= 0 and x + w <= 1920

    def test_every_dimension_is_even(self):
        graph = inset_filtergraph(1920, 1080, 1080, 1920, (1501, 881, 351, 201))
        cam = graph.split("[ca]")[-1].split("[cam]")[0]
        for key in ("w=", "h=", "x=", "y="):
            assert int(cam.split(key)[1].split(":")[0].split(",")[0]) % 2 == 0

    def test_cam_on_top_places_camera_first(self):
        graph = inset_filtergraph(1920, 1080, 1080, 1920, (50, 400, 320, 180), cam_on_top=True)
        assert "split=2" in graph
        assert "[cam][screen]vstack=inputs=2" in graph
        assert "gblur" not in graph
        # Gameplay crop should not include the left-edge webcam (x=50..370)
        screen = graph.split("[sa]")[-1].split("[screen]")[0]
        sx = int(screen.split("x=")[1].split(":")[0])
        assert sx >= 370

    def test_cam_on_top_is_gpu_render_compatible(self):
        import gpu_render
        graph = inset_filtergraph(1920, 1080, 1080, 1920, (50, 400, 320, 180), cam_on_top=True)
        layers = gpu_render.layers_from_graph(graph, 1920, 1080, 1080, 1920)
        assert len(layers) == 2
        assert layers[0]["dst"][1] == 0
        assert layers[0]["dst"][3] + layers[1]["dst"][3] == 1920

    def test_mid_left_webcam_centers_face_and_keeps_chin(self):
        # Mid-left streamer webcam (e.g. Kai Cenat style): face at x=160, y=450, 80x80
        face = [160, 450, 80, 80]
        x, y, w, h = inset_box(face, *HD, face=True)
        face_cx = 160 + 40
        box_cx = x + w / 2.0
        # Face should be near horizontal center of the webcam crop, not jammed to the right
        assert abs(box_cx - face_cx) < w * 0.2
        # Chin/shoulders below the face must not be cut off
        assert (y + h) >= (450 + 80) + 40


class TestCandidateFiltering:
    def test_picks_cornered_candidate_over_larger_centered_character(self):
        from camera_inset import pick_cornered_candidate
        center_char = {'box': [800, 300, 300, 300], 'score': 90000}
        webcam = {'box': [50, 400, 180, 120], 'score': 21600}
        picked, is_face = pick_cornered_candidate([center_char, webcam], None, 1920, 1080)
        assert picked == webcam['box']
        assert is_face is True


class TestStreamerLayout:
    def test_app_layout_env_streamer(self):
        from app import layout_env
        env = layout_env(["streamer"])
        assert env.get("STREAMER_LAYOUT") == "1"
        assert env.get("SCREENCAST_LAYOUT") == "1"
        assert env.get("CAM_ON_TOP") == "1"

    def test_screencast_filtergraph_cam_on_top(self):
        from screencast_layout import screencast_filtergraph
        g = screencast_filtergraph(1920, 1080, 1080, 1920, (500, 300), (0, 1200), cam_on_top=True)
        assert "[bg][speaker]overlay=x=0:y=0[top]" in g
        assert "[top][content]overlay=" in g

    def test_streamer_locks_all_scenes_to_static_inset(self, monkeypatch):
        monkeypatch.setenv("STREAMER_LAYOUT", "1")
        from camera_inset import lock_streamer_scenes
        scenes = [(0, 100), (100, 250), (250, 400), (400, 600)]
        strategies = ['TRACK', 'GENERAL', 'TRACK', 'TRACK']
        insets = {}
        fixed_box = (50, 400, 320, 180)
        lock_streamer_scenes(scenes, strategies, insets, fixed_box)
        assert all(s == 'INSET' for s in strategies)
        assert len(insets) == 4
        assert all(insets[s[0]] == fixed_box for s in scenes)

    def test_stable_box_streamer_tolerance(self, monkeypatch):
        monkeypatch.setenv("STREAMER_LAYOUT", "1")
        from camera_inset import stable_box
        boxes = [
            (50, 400, 320, 180),
            (52, 401, 320, 180),
            (600, 200, 100, 100),
            (800, 300, 150, 150),
        ]
        res = stable_box(boxes, 1920, 1080)
        assert res is not None
        assert abs(res[0] - 51) <= 2



