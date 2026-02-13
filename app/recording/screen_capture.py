import time
import numpy as np
import mss
from PyQt6.QtCore import QThread, pyqtSignal


class ScreenCaptureThread(QThread):
    frame_ready = pyqtSignal(np.ndarray, float)  # frame, timestamp

    def __init__(self, fps=30, region=None, parent=None):
        super().__init__(parent)
        self.fps = fps
        self.region = region  # dict: {"left": x, "top": y, "width": w, "height": h} or None for full screen
        self._running = False
        self._paused = False

    def run(self):
        self._running = True
        frame_interval = 1.0 / self.fps
        start_time = time.perf_counter()

        with mss.mss() as sct:
            monitor = self.region if self.region else sct.monitors[1]

            while self._running:
                if self._paused:
                    time.sleep(0.05)
                    continue

                loop_start = time.perf_counter()
                timestamp = loop_start - start_time

                screenshot = sct.grab(monitor)
                frame = np.array(screenshot)
                # mss returns BGRA, convert to BGR for opencv compatibility
                frame = frame[:, :, :3]

                self.frame_ready.emit(frame, timestamp)

                elapsed = time.perf_counter() - loop_start
                sleep_time = frame_interval - elapsed
                if sleep_time > 0:
                    time.sleep(sleep_time)

    def pause(self):
        self._paused = True

    def resume(self):
        self._paused = False

    def stop(self):
        self._running = False
        self.wait(5000)
