import sys
import weakref

import cv2
import numpy as np
import pytest

from analysis.smoothing import study
from droneload.vision import detect
from testing import vibration_test

COUNT = 12

@pytest.fixture
def video(tmp_path):
    path = str(tmp_path / "source.mp4")
    frame = vibration_test.make_frame(240)
    writer = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), 20, vibration_test.SIZE)
    for _ in range(COUNT):
        writer.write(frame)
    writer.release()
    return path

@pytest.fixture
def captures(monkeypatch):
    """Record every capture opened, whether it was released, and the most decoded frames alive at once."""
    class Capture:
        opened, alive, peak = [], weakref.WeakValueDictionary(), 0

        def __init__(self, source):
            self.capture, self.released = real_capture(source), False
            Capture.opened.append(self)

        def read(self):
            ok, frame = self.capture.read()
            if ok:
                Capture.alive[id(frame)] = frame
                Capture.peak = max(Capture.peak, len(Capture.alive))
            return ok, frame

        def grab(self):
            return self.capture.grab()

        def get(self, prop):
            return self.capture.get(prop)

        def release(self):
            self.released = True
            self.capture.release()

    real_capture = cv2.VideoCapture
    monkeypatch.setattr(cv2, "VideoCapture", Capture)
    return Capture

@pytest.fixture
def writers(monkeypatch):
    """Replace the video writer with one that fails on its first frame."""
    class Writer:
        opened = []

        def __init__(self, *args):
            self.released = False
            Writer.opened.append(self)

        def isOpened(self):
            return True

        def write(self, frame):
            raise RuntimeError("disk full")

        def release(self):
            self.released = True

    monkeypatch.setattr(cv2, "VideoWriter", Writer)
    return Writer

def assert_streamed(captures):
    assert captures.peak <= 3
    assert captures.opened and all(capture.released for capture in captures.opened)

def test_video_frames_can_be_read_again(video):
    frames = vibration_test.VideoFrames(video)
    listed = list(frames)
    assert len(frames) == len(listed) == COUNT and frames.fps == 20
    for _ in range(2):
        assert all((a == b).all() for a, b in zip(frames, listed, strict=True))

def test_shake_rates_stream_matches_list(video, captures):
    detector = detect.make_detector()
    streamed = vibration_test.shake_rates(vibration_test.VideoFrames(video), detector)
    assert_streamed(captures)
    listed = vibration_test.shake_rates(list(vibration_test.VideoFrames(video)), detector)
    assert repr(streamed) == repr(listed)  # repr, because nan != nan

def test_detect_runs_stream_matches_list(video, captures):
    streamed = study.detect_runs(vibration_test.VideoFrames(video), "DICT_4X4_50", seeds=(1, 2))
    assert_streamed(captures)
    assert streamed == study.detect_runs(list(vibration_test.VideoFrames(video)), "DICT_4X4_50", seeds=(1, 2))
    mild = [run for run in streamed.runs if run.level == "mild"]
    assert mild[0].steady is mild[1].steady

def test_write_streams(video, captures, tmp_path, monkeypatch):
    out = str(tmp_path / "out.mp4")
    monkeypatch.setattr(sys, "argv", ["vibration_test", "--source", video, "--write", out])
    vibration_test.main()
    assert_streamed(captures)
    assert len(captures.opened) == 2  # count and capture, with no extra opens to get the dimensions
    written = vibration_test.VideoFrames(out)
    assert len(written) == COUNT and written.fps == 20

def test_each_level_is_detected_once_per_frame(monkeypatch):
    calls = []
    monkeypatch.setattr(vibration_test, "find_markers", lambda *args: calls.append(1) or [(0, 640, 360, 240)])
    vibration_test.shake_rates([vibration_test.make_frame(240)] * COUNT, None)
    assert len(calls) == COUNT * len(vibration_test.SHAKE_LEVELS)

def test_capture_is_released_when_detection_fails(video, captures, monkeypatch):
    def fail(*args):
        raise RuntimeError("detector failed")
    monkeypatch.setattr(vibration_test, "find_markers", fail)
    frames = vibration_test.VideoFrames(video)
    with pytest.raises(RuntimeError, match="detector failed"):
        vibration_test.shake_rates(frames, None)
    assert_streamed(captures)
    with pytest.raises(RuntimeError, match="detector failed"):
        study.detect_runs(frames, "DICT_4X4_50")
    assert_streamed(captures)

def test_failed_writer_open_releases_writer(video, writers, monkeypatch):
    monkeypatch.setattr(writers, "isOpened", lambda self: False)
    frames = vibration_test.VideoFrames(video)
    with pytest.raises(OSError, match="Cannot write shaken video"):
        vibration_test.write_shaken(frames, 20, vibration_test.SHAKE_LEVELS["mild"], "out.mp4")
    assert [writer.released for writer in writers.opened] == [True]

def test_capture_and_writer_are_released_when_writing_fails(video, captures, writers):
    frames = vibration_test.VideoFrames(video)
    with pytest.raises(RuntimeError, match="disk full"):
        vibration_test.write_shaken(frames, 20, vibration_test.SHAKE_LEVELS["mild"], "out.mp4")
    assert_streamed(captures)
    assert [writer.released for writer in writers.opened] == [True]

@pytest.mark.parametrize("source, out", [("missing.mp4", "out.mp4"), ("source.mp4", "./source.mp4")])
def test_write_rejects_bad_paths(video, tmp_path, monkeypatch, source, out):
    # Streaming reads the source while writing, so writing over it would destroy it
    monkeypatch.chdir(tmp_path)
    before = (tmp_path / "source.mp4").read_bytes()
    monkeypatch.setattr(sys, "argv", ["vibration_test", "--source", source, "--write", out])
    with pytest.raises(SystemExit):
        vibration_test.main()
    assert (tmp_path / "source.mp4").read_bytes() == before

@pytest.mark.parametrize("phase", [1.7, np.float64(1.7)])
def test_rolling_wobble_matches_full_map(phase):
    frame = np.random.default_rng(0).integers(0, 256, (120, 160, 3), np.uint8)
    map_x, map_y = np.meshgrid(np.arange(160, dtype=np.float32), np.arange(120, dtype=np.float32))
    map_x += 6.4 * np.sin(2 * np.pi * map_y / vibration_test.WOBBLE_PERIOD + phase)
    expected = cv2.remap(frame, map_x, map_y, cv2.INTER_LINEAR)
    for _ in range(2):  # the second call uses the cached grid
        assert (vibration_test.rolling_wobble(frame, 6.4, phase) == expected).all()

def test_shortest_side_is_computed_once_per_marker(monkeypatch):
    calls, real = [], detect.marker_min_side
    monkeypatch.setattr(detect, "marker_min_side", lambda corner: calls.append(1) or real(corner))
    assert len(vibration_test.find_markers(vibration_test.make_frame(240), detect.make_detector())) == 1
    assert len(calls) == 1
