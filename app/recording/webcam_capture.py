import time
import numpy as np
import cv2
from PyQt6.QtCore import QThread, pyqtSignal


class WebcamCaptureThread(QThread):
    frame_ready = pyqtSignal(np.ndarray, float)  # frame (BGR), timestamp

    def __init__(self, device_index=0, resolution=(640, 480), fps=30, parent=None):
        super().__init__(parent)
        self.device_index = device_index
        self.resolution = resolution
        self.fps = fps
        self._running = False
        self._paused = False

    def run(self):
        self._running = True
        cap = cv2.VideoCapture(self.device_index)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.resolution[0])
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.resolution[1])
        cap.set(cv2.CAP_PROP_FPS, self.fps)

        frame_interval = 1.0 / self.fps
        start_time = time.perf_counter()

        try:
            while self._running:
                if self._paused:
                    time.sleep(0.05)
                    continue

                loop_start = time.perf_counter()
                ret, frame = cap.read()
                if ret:
                    timestamp = loop_start - start_time
                    self.frame_ready.emit(frame, timestamp)

                elapsed = time.perf_counter() - loop_start
                sleep_time = frame_interval - elapsed
                if sleep_time > 0:
                    time.sleep(sleep_time)
        finally:
            cap.release()

    def pause(self):
        self._paused = True

    def resume(self):
        self._paused = False

    def stop(self):
        self._running = False
        self.wait(5000)
