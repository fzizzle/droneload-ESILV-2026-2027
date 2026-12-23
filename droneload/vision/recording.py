import queue
import threading
import cv2

RECORD_CODEC      = "mp4v"
QUEUE_FRAMES      = 15   # half a second at 30 fps, about 40 MB at 1280x720
MAX_CATCH_UP      = 10   # most copies of one frame, so real time holds down to 3 fps
CLOSE_TIMEOUT_SEC = 5.0

def open_writer(path, fps, size):
    """A cv2.VideoWriter that is ready to write, or OSError."""
    writer = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*RECORD_CODEC), fps, size)
    if not writer.isOpened():
        writer.release()
        raise OSError(f"Cannot record to {path}")
    return writer

class LiveRecorder:
    """Encodes on its own thread, dropping frames instead of making the caller wait.

    Call accept() with the number of frames due, then write() once per frame it accepts.
    Only one thread may call these methods.
    """

    def __init__(self, path, fps, size):
        self.path    = path
        self.offered = 0      # frames due so far, whether written or dropped
        self.written = 0      # frames encoded; only the worker changes it
        self.failed  = False
        self._writer = open_writer(path, fps, size)
        self._queue  = queue.Queue(maxsize=QUEUE_FRAMES + 1)  # reserve one slot for the stop signal
        self._thread = threading.Thread(target=self._encode, name="recorder", daemon=True)
        try:
            self._thread.start()
        except RuntimeError as error:
            self._writer.release()
            raise OSError(f"Cannot start recorder for {path}") from error

    def accept(self, due: int) -> int:
        """How many of the due frames to write now. The rest are dropped for good."""
        self.offered += due
        if self.failed:
            return 0
        return min(due, MAX_CATCH_UP, max(0, QUEUE_FRAMES - self._queue.qsize()))

    def write(self, frame):
        """Queue a frame. The caller must not change it afterwards."""
        self._queue.put_nowait(frame)

    def release(self):
        """Finish the queued frames, waiting at most CLOSE_TIMEOUT_SEC, and report the result."""
        self._queue.put_nowait(None)
        self._thread.join(CLOSE_TIMEOUT_SEC)
        if self._thread.is_alive():
            print(f"[ERROR] The recorder did not finish in time. {self.path} may be unreadable.")
        elif self.failed:
            print(f"[ERROR] {self.path} is incomplete.")
        else:
            print(f"[INFO] Video saved to {self.path}")
        dropped = self.offered - self.written
        if dropped:
            print(f"[WARNING] Recording dropped {dropped} of {self.offered} frames, "
                  "so it is shorter than real time.")

    def _encode(self):
        # Only this thread touches the writer, so release() cannot interrupt a write
        try:
            try:
                while (frame := self._queue.get()) is not None:
                    self._writer.write(frame)
                    self.written += 1
            finally:
                self._writer.release()
        except Exception as error:
            self.failed = True
            print(f"[ERROR] Recording failed, detection continues: {error}")
