from signal_iq.edge.perception import count_stopped


def box(cx, cy, h=40):
    return [cx - 20, cy - h // 2, cx + 20, cy + h // 2]


def test_queued_vehicles_count_as_stopped():
    queue = [box(100, 400), box(100, 340), box(100, 280)]
    jittered = [box(101, 401), box(100, 339), box(102, 281)]
    assert count_stopped(queue, jittered) == 3


def test_flowing_platoon_is_not_stopped():
    # Cars 60 px apart moving 30 px between frames: no car stays near any old position.
    before = [box(100, 400), box(100, 340), box(100, 280)]
    after = [box(100, 430), box(100, 370), box(100, 310)]
    assert count_stopped(before, after) == 0


def test_one_previous_box_matches_only_one_vehicle():
    before = [box(100, 400)]
    after = [box(100, 401), box(104, 403)]
    assert count_stopped(before, after) == 1


def test_new_arrivals_are_not_stopped():
    assert count_stopped([], [box(100, 400)]) == 0


def test_looping_video_never_reports_an_empty_road_at_the_clip_end(tmp_path):
    import cv2
    import numpy as np
    from signal_iq.edge.perception import FrameSource, VideoPerception

    clip = tmp_path / "tiny.mp4"
    writer = cv2.VideoWriter(str(clip), cv2.VideoWriter_fourcc(*"mp4v"), 10.0, (64, 48))
    for k in range(12):
        writer.write(np.full((48, 64, 3), k * 10, dtype=np.uint8))
    writer.release()

    feed = FrameSource(str(clip))
    frames = [feed.read_after(0.3) for _ in range(40)]      # runs past the end of the 12-frame clip several times
    feed.close()
    assert all(f is not None for f in frames)

    class OneBox:
        def detect(self, frame):
            return [{"bbox": [5, 5, 30, 30], "confidence": 0.9, "class_name": "car"}]

    class MissingFrameFeed:
        def read(self):
            return None

        def read_after(self, gap):
            return None

    vp = VideoPerception.__new__(VideoPerception)
    vp.detector, vp.send_frames, vp._frames = OneBox(), False, {}
    vp._last = ([7.0, 3.0, 5.0, 1.0], [2.0, 0.0, 1.0, 0.0])
    vp.feeds = [MissingFrameFeed() for _ in range(4)]
    assert vp.observe() == ([7.0, 3.0, 5.0, 1.0], [2.0, 0.0, 1.0, 0.0])
