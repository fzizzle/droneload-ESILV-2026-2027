import cv2
from picamera2 import Picamera2

class PiCamera2Source:
    def __init__(self, size=(1280, 720), format="RGB888"):
        self.size   = size
        self.format = format
        self.picam2 = None

    def open(self):
        self.release()
        self.picam2 = Picamera2()
        try:
            config = self.picam2.create_preview_configuration(
                main={"size": self.size, "format": self.format}
            )
            self.picam2.configure(config)
            self.picam2.start()

            # Reduce motion blur + compensate with gain
            self.picam2.set_controls({
                "ExposureTime": 5000,
                "AnalogueGain": 4.0
            })
        except BaseException:   # includes Ctrl+C, which must not leave the camera open either
            try:
                self.release()
            except Exception as error:
                print(f"[WARNING] Camera cleanup failed: {error}")
            raise
        return True

    def read(self):
        if self.picam2 is None:
            return False, None
        frame = self.picam2.capture_array()
        # Picamera2 RGB888 arrays are already in OpenCV's BGR order.
        if self.format != "RGB888":
            frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
        return True, frame

    def release(self):
        if self.picam2 is None:
            return
        picam2, self.picam2 = self.picam2, None
        try:
            picam2.stop()
        finally:
            picam2.close()   # stop() alone keeps the device acquired
