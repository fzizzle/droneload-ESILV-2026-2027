"""PiCamera2Source against a fake picamera2 module, so no Raspberry Pi is needed."""
import importlib.util
import sys
from types import SimpleNamespace
from unittest.mock import MagicMock

import numpy as np
import pytest

MODULE = "droneload.vision.camera_picamera2"

@pytest.fixture
def pi(monkeypatch):
    """The camera module, and the fake Picamera2 class it was imported with."""
    picamera2_class = MagicMock(side_effect=lambda: MagicMock())
    monkeypatch.setitem(sys.modules, "picamera2", SimpleNamespace(Picamera2=picamera2_class))
    spec = importlib.util.find_spec(MODULE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return SimpleNamespace(module=module, picamera2_class=picamera2_class)

def test_rgb888_frame_is_returned_unchanged(pi):
    camera = pi.module.PiCamera2Source(size=(4, 2))
    camera.open()
    frame = np.full((2, 4, 3), (255, 10, 0), np.uint8)   # blue, in BGR order
    camera.picam2.capture_array.return_value = frame

    ok, result = camera.read()

    assert ok
    assert result is frame   # neither swapped nor copied
    camera.picam2.create_preview_configuration.assert_called_once_with(
        main={"size": (4, 2), "format": "RGB888"})

def test_bgr888_frame_is_converted_to_bgr(pi):
    camera = pi.module.PiCamera2Source(format="BGR888")
    camera.open()
    camera.picam2.capture_array.return_value = np.full((2, 4, 3), (0, 10, 255), np.uint8)   # blue, in RGB order

    ok, result = camera.read()

    assert ok
    assert result[0, 0].tolist() == [255, 10, 0]

def test_release_stops_and_closes_once(pi):
    camera = pi.module.PiCamera2Source()
    camera.release()   # never opened
    camera.open()
    device = camera.picam2

    camera.release()
    camera.release()

    assert [call[0] for call in device.method_calls[-2:]] == ["stop", "close"]
    device.stop.assert_called_once_with()
    device.close.assert_called_once_with()
    assert camera.read() == (False, None)

def test_release_closes_when_stop_fails(pi):
    camera = pi.module.PiCamera2Source()
    camera.open()
    device = camera.picam2
    device.stop.side_effect = RuntimeError("stop failed")

    with pytest.raises(RuntimeError, match="stop failed"):
        camera.release()

    device.close.assert_called_once_with()
    assert camera.picam2 is None

def test_reopen_closes_previous_camera_first(pi):
    camera = pi.module.PiCamera2Source()
    camera.open()
    first, second = camera.picam2, MagicMock()

    def create():
        first.close.assert_called_once_with()   # the device allows only one owner
        return second

    pi.picamera2_class.side_effect = create

    assert camera.open()
    assert camera.picam2 is second

@pytest.mark.parametrize("step", ["create_preview_configuration", "configure", "start", "set_controls"])
def test_failed_startup_closes_camera(pi, step):
    device = MagicMock()
    getattr(device, step).side_effect = RuntimeError("startup failed")
    pi.picamera2_class.side_effect = [device, MagicMock()]
    camera = pi.module.PiCamera2Source()

    with pytest.raises(RuntimeError, match="startup failed"):
        camera.open()

    device.close.assert_called_once_with()
    assert camera.read() == (False, None)
    assert camera.open()   # a later attempt can still succeed

def test_failed_cleanup_does_not_hide_startup_error(pi, capsys):
    device = MagicMock()
    device.start.side_effect = RuntimeError("startup failed")
    device.close.side_effect = RuntimeError("close failed")
    pi.picamera2_class.side_effect = [device]
    camera = pi.module.PiCamera2Source()

    with pytest.raises(RuntimeError, match="startup failed"):
        camera.open()

    assert "close failed" in capsys.readouterr().out
    assert camera.picam2 is None
