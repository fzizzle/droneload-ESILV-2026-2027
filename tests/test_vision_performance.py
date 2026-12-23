import sys
import threading
import time

import cv2
import numpy as np
import pytest

from droneload.vision import detect, recording

FRAME = np.zeros((48, 64, 3), np.uint8)
SIZE  = (64, 48)

class Camera:
    """Gives its frames, then ends (a file) or raises Ctrl+C (a live camera)."""
    fps = 30

    def __init__(self, count, finite=False, opens=True, delay=0.0):
        self.left, self.finite, self.opens, self.delay = count, finite, opens, delay
        self.releases = 0

    def open(self):
        if isinstance(self.opens, BaseException):
            raise self.opens
        return self.opens

    def read(self):
        time.sleep(self.delay)
        if self.left == 0:
            if self.finite:
                return False, None
            raise KeyboardInterrupt
        self.left -= 1
        return True, FRAME.copy()

    def release(self):
        self.releases += 1

class Writer:
    """Stands in for cv2.VideoWriter. The gate holds back every write until it is set."""
    def __init__(self, delay=0.0, error=None):
        self.delay, self.error = delay, error
        self.frames, self.released = [], 0
        self.gate = threading.Event()
        self.gate.set()

    def write(self, frame):
        self.gate.wait()
        time.sleep(self.delay)
        if self.error is not None:
            raise self.error
        self.frames.append(frame)

    def release(self):
        self.released += 1

@pytest.fixture
def run(tmp_path, monkeypatch):
    def run(camera, *argv, writer=None):
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(detect, "make_camera", lambda source: camera)
        monkeypatch.setattr(sys, "argv", ["detect", *argv])
        if writer is not None:
            monkeypatch.setattr(recording, "open_writer", lambda *args: writer)
            monkeypatch.setattr(detect, "open_writer", lambda *args: writer)
        detect.main()
    return run

@pytest.fixture
def held(monkeypatch):
    """A live recorder whose encoder is stuck until the gate opens."""
    writer = Writer()
    writer.gate.clear()
    monkeypatch.setattr(recording, "open_writer", lambda *args: writer)
    recorder = recording.LiveRecorder("out.mp4", 30, SIZE)
    yield recorder, writer
    writer.gate.set()

@pytest.fixture
def drawn(monkeypatch):
    calls, annotate = [], detect.annotate
    monkeypatch.setattr(detect, "annotate", lambda *args: calls.append(1) or annotate(*args))
    return calls

def test_stuck_encoder_never_blocks_and_queue_stays_bounded(held, capsys):
    recorder, writer = held
    start = time.perf_counter()
    for _ in range(100):
        for _ in range(recorder.accept(1)):
            recorder.write(FRAME)
    assert time.perf_counter() - start < 1.0

    writer.gate.set()
    recorder.release()
    # The encoder may already hold one frame besides the queued ones
    assert recording.QUEUE_FRAMES <= len(writer.frames) <= recording.QUEUE_FRAMES + 1
    assert writer.released == 1
    assert f"dropped {100 - len(writer.frames)} of 100 frames" in capsys.readouterr().out

def test_large_gap_is_not_replayed(held):
    recorder, _ = held
    assert recorder.accept(detect.frames_due(0.0, recorder.offered)) == 1
    assert recorder.accept(detect.frames_due(60.0, recorder.offered)) == recording.MAX_CATCH_UP
    # The rest of the minute is forgotten: the next frame owes only itself
    assert recorder.accept(detect.frames_due(60.0 + 1 / 30, recorder.offered)) == 1
    recorder.release()

def test_release_gives_up_on_a_hung_encoder(held, monkeypatch, capsys):
    recorder, writer = held
    monkeypatch.setattr(recording, "CLOSE_TIMEOUT_SEC", 0.05)
    recorder.write(FRAME)
    recorder.release()

    assert writer.released == 0                       # still in use by the encoder
    assert "did not finish in time" in capsys.readouterr().out

def test_slow_recording_does_not_slow_live_detection(run):
    camera, writer = Camera(40, delay=0.01), Writer(delay=0.1)
    seen = []
    read = camera.read
    camera.read = lambda: seen.append(time.perf_counter()) or read()
    run(camera, "--record", "out.mp4", writer=writer)

    assert len(seen) == 41
    assert seen[-1] - seen[0] < 2.0                   # encoding every frame due would never catch up
    assert writer.released == 1
    assert camera.releases == 1

def test_slow_file_recording_keeps_every_frame(run):
    writer = Writer(delay=0.01)
    run(Camera(30, finite=True), "--record", "out.mp4", writer=writer)

    assert len(writer.frames) == 30
    assert writer.released == 1

def test_encoder_failure_leaves_live_detection_running(run, capsys):
    camera, writer = Camera(20, delay=0.005), Writer(error=RuntimeError("disk full"))
    run(camera, "--record", "out.mp4", writer=writer)

    assert camera.left == 0
    assert camera.releases == writer.released == 1
    out = capsys.readouterr().out
    assert out.count("disk full") == 1
    assert "out.mp4 is incomplete" in out
    assert "Video saved" not in out

def test_failed_thread_start_closes_writer(run, monkeypatch, capsys):
    def fail(thread):
        raise RuntimeError("thread unavailable")
    monkeypatch.setattr(threading.Thread, "start", fail)
    camera, writer = Camera(3), Writer()
    run(camera, "--record", "out.mp4", writer=writer)
    assert camera.left == 0
    assert writer.released == 1
    assert "Cannot start recorder" in capsys.readouterr().out

def test_failed_file_write_does_not_report_success(run, capsys):
    writer = Writer(error=OSError("disk full"))
    with pytest.raises(OSError, match="disk full"):
        run(Camera(3, finite=True), "--record", "out.mp4", writer=writer)
    assert writer.released == 1
    assert "Video saved" not in capsys.readouterr().out

def test_recorder_that_cannot_open_live(run, capsys):
    camera = Camera(5)
    run(camera, "--record", "missing/out.mp4")

    assert camera.left == 0
    assert camera.releases == 1
    out = capsys.readouterr().out
    assert out.count("Cannot record to missing/out.mp4") == 1
    assert "Video saved" not in out

def test_recorder_that_cannot_open_for_a_file(run):
    camera = Camera(5, finite=True)
    with pytest.raises(SystemExit) as error:
        run(camera, "--record", "missing/out.mp4")

    assert error.value.code == 1
    assert camera.left == 4                           # stopped at the first frame
    assert camera.releases == 1

def test_headless_file_draws_only_saved_images(run, drawn):
    run(Camera(10, finite=True))
    assert len(drawn) == 2                            # the first debug image and the final one
    assert cv2.imread(detect.DEBUG_IMAGE_PATH) is not None

def test_live_recording_draws_only_frames_it_writes(run, drawn, monkeypatch):
    monkeypatch.setattr(detect, "SAVE_EVERY_SEC", float("inf"))
    monkeypatch.setattr(detect, "frames_due", lambda elapsed_s, written: 1 if written == 0 else 0)
    writer = Writer()
    run(Camera(10), "--record", "out.mp4", writer=writer)
    assert len(drawn) == len(writer.frames) == 1

@pytest.mark.parametrize("opens, error", [(False, SystemExit), (RuntimeError("busy"), RuntimeError)])
def test_camera_released_when_it_fails_to_open(run, opens, error):
    camera = Camera(1, opens=opens)
    with pytest.raises(error):
        run(camera)
    assert camera.releases == 1

def test_ctrl_c_during_startup_releases_the_camera(run):
    camera = Camera(1, opens=KeyboardInterrupt())
    run(camera)
    assert camera.releases == 1

def test_camera_released_when_the_log_cannot_open(run, monkeypatch):
    monkeypatch.setattr(detect, "DETECTION_LOG", "missing/detections.csv")
    camera = Camera(1)
    with pytest.raises(FileNotFoundError):
        run(camera)
    assert camera.releases == 1

def test_failing_cleanup_does_not_skip_the_rest(run, monkeypatch):
    closed = []
    camera, writer = Camera(1), Writer()
    camera.release = lambda: closed.append("camera")

    def broken():
        raise RuntimeError("no display")
    monkeypatch.setattr(detect.cv2, "imshow", lambda name, image: None)
    monkeypatch.setattr(detect.cv2, "waitKey", lambda delay: -1)
    monkeypatch.setattr(detect.cv2, "destroyAllWindows", broken)
    with pytest.raises(RuntimeError, match="no display"):
        run(camera, "--show", "--record", "out.mp4", writer=writer)
    assert closed == ["camera"]
    assert writer.released == 1

def test_side_computed_once_and_csv_flushed_once_per_frame(run, monkeypatch):
    corners = [np.array([[[x, 5], [x + 15, 5], [x + 15, 20], [x, 20]]], np.float32) for x in (2, 22, 42)]
    sides, flushes = [], []
    min_side, init_csv = detect.marker_min_side, detect.init_csv

    class Detector:
        def detectMarkers(self, gray):
            return corners, np.array([[0], [1], [2]]), None

    class Log:
        def __init__(self, path):
            self.file, self.writer = init_csv(path)
        def flush(self):
            flushes.append(1)
            self.file.flush()
        def close(self):
            self.file.close()

    def fake_init_csv(path):
        log = Log(path)
        return log, log.writer

    monkeypatch.setattr(detect, "make_detector", lambda name: Detector())
    monkeypatch.setattr(detect, "marker_min_side", lambda corner: sides.append(1) or min_side(corner))
    monkeypatch.setattr(detect, "init_csv", fake_init_csv)
    run(Camera(2, finite=True), "--no-track")

    assert len(sides) == 6                            # three markers in two frames
    assert len(flushes) == 1                          # the second frame is inside the cooldown
