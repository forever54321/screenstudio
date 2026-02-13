import os
import time
import subprocess
import numpy as np
from PyQt6.QtCore import QObject, pyqtSignal

from app.recording.screen_capture import ScreenCaptureThread
from app.recording.webcam_capture import WebcamCaptureThread
from app.recording.audio_capture import AudioCapture
from app.utils.config import TEMP_DIR, DEFAULT_FPS


class Recorder(QObject):
    recording_started = pyqtSignal()
    recording_stopped = pyqtSignal(str)  # output file path
    recording_paused = pyqtSignal()
    recording_resumed = pyqtSignal()
    duration_updated = pyqtSignal(float)  # seconds elapsed

    def __init__(self, parent=None):
        super().__init__(parent)
        self.fps = DEFAULT_FPS
        self.screen_capture = None
        self.webcam_capture = None
        self.audio_capture = None

        self._record_screen = True
        self._record_webcam = False
        self._record_audio = True
        self._region = None

        self._screen_frames = []
        self._webcam_frames = []
        self._start_time = None
        self._is_recording = False
        self._ffmpeg_process = None

    @property
    def is_recording(self):
        return self._is_recording

    def set_region(self, region):
        self._region = region

    def set_record_webcam(self, enabled):
        self._record_webcam = enabled

    def set_record_audio(self, enabled):
        self._record_audio = enabled

    def start(self):
        self._screen_frames = []
        self._webcam_frames = []
        self._start_time = time.perf_counter()
        self._is_recording = True

        # Start screen capture
        if self._record_screen:
            self.screen_capture = ScreenCaptureThread(fps=self.fps, region=self._region)
            self.screen_capture.frame_ready.connect(self._on_screen_frame)
            self.screen_capture.start()

        # Start webcam capture
        if self._record_webcam:
            self.webcam_capture = WebcamCaptureThread(fps=self.fps)
            self.webcam_capture.frame_ready.connect(self._on_webcam_frame)
            self.webcam_capture.start()

        # Start audio capture
        if self._record_audio:
            self.audio_capture = AudioCapture()
            self.audio_capture.start()

        self.recording_started.emit()

    def pause(self):
        if self.screen_capture:
            self.screen_capture.pause()
        if self.webcam_capture:
            self.webcam_capture.pause()
        if self.audio_capture:
            self.audio_capture.pause()
        self.recording_paused.emit()

    def resume(self):
        if self.screen_capture:
            self.screen_capture.resume()
        if self.webcam_capture:
            self.webcam_capture.resume()
        if self.audio_capture:
            self.audio_capture.resume()
        self.recording_resumed.emit()

    def stop(self):
        self._is_recording = False

        if self.screen_capture:
            self.screen_capture.stop()
        if self.webcam_capture:
            self.webcam_capture.stop()

        audio_file = None
        if self.audio_capture:
            self.audio_capture.stop()
            audio_file = self.audio_capture.save()

        # Write screen frames to video
        video_file = self._write_video()

        # Mux audio + video if both exist
        if video_file and audio_file:
            output = os.path.join(TEMP_DIR, f"recording_{int(time.time())}.mp4")
            self._mux_audio_video(video_file, audio_file, output)
            # Clean up temp files
            try:
                os.remove(video_file)
                os.remove(audio_file)
            except OSError:
                pass
        elif video_file:
            output = video_file
        else:
            output = None

        self.recording_stopped.emit(output or "")

    def _on_screen_frame(self, frame, timestamp):
        self._screen_frames.append(frame.copy())
        self.duration_updated.emit(timestamp)

    def _on_webcam_frame(self, frame, timestamp):
        self._webcam_frames.append(frame.copy())

    def _write_video(self):
        if not self._screen_frames:
            return None

        output_path = os.path.join(TEMP_DIR, "screen_raw.mp4")
        h, w = self._screen_frames[0].shape[:2]

        try:
            process = subprocess.Popen(
                [
                    "ffmpeg", "-y",
                    "-f", "rawvideo",
                    "-vcodec", "rawvideo",
                    "-s", f"{w}x{h}",
                    "-pix_fmt", "bgr24",
                    "-r", str(self.fps),
                    "-i", "-",
                    "-c:v", "libx264",
                    "-preset", "ultrafast",
                    "-pix_fmt", "yuv420p",
                    output_path,
                ],
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

            for frame in self._screen_frames:
                process.stdin.write(frame.tobytes())

            process.stdin.close()
            process.wait(timeout=60)
            self._screen_frames = []
            return output_path
        except FileNotFoundError:
            # ffmpeg not found - fall back to opencv
            return self._write_video_opencv()
        except Exception:
            return None

    def _write_video_opencv(self):
        import cv2
        if not self._screen_frames:
            return None

        output_path = os.path.join(TEMP_DIR, "screen_raw.mp4")
        h, w = self._screen_frames[0].shape[:2]
        fourcc = cv2.VideoWriter.fourcc(*"mp4v")
        writer = cv2.VideoWriter(output_path, fourcc, self.fps, (w, h))

        for frame in self._screen_frames:
            writer.write(frame)

        writer.release()
        self._screen_frames = []
        return output_path

    def _mux_audio_video(self, video_path, audio_path, output_path):
        try:
            subprocess.run(
                [
                    "ffmpeg", "-y",
                    "-i", video_path,
                    "-i", audio_path,
                    "-c:v", "copy",
                    "-c:a", "aac",
                    "-shortest",
                    output_path,
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=120,
            )
        except (FileNotFoundError, subprocess.TimeoutExpired):
            # If ffmpeg fails, just use the video without audio
            import shutil
            shutil.copy2(video_path, output_path)

    def get_audio_level(self):
        if self.audio_capture:
            return self.audio_capture.level
        return 0.0
