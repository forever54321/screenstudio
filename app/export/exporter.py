import os
import subprocess
import cv2
import numpy as np
from PyQt6.QtCore import QThread, pyqtSignal

from app.annotations.text_overlay import TextOverlay
from app.annotations.shapes import Shape
from app.effects.zoom_pan import ZoomPanEffect
from app.effects.transitions import Transition
from app.utils.config import DEFAULT_EXPORT_FPS, DEFAULT_EXPORT_BITRATE


class ExportThread(QThread):
    progress = pyqtSignal(int)  # 0-100
    finished = pyqtSignal(str)  # output path
    error = pyqtSignal(str)

    def __init__(self, project_data, output_path, fps=DEFAULT_EXPORT_FPS,
                 resolution=None, bitrate=DEFAULT_EXPORT_BITRATE,
                 output_format="mp4", parent=None):
        super().__init__(parent)
        self.project_data = project_data
        self.output_path = output_path
        self.fps = fps
        self.resolution = resolution  # (width, height) or None for source resolution
        self.bitrate = bitrate
        self.output_format = output_format
        self._cancelled = False

    def cancel(self):
        self._cancelled = True

    def run(self):
        try:
            clips = self.project_data.get("clips", [])
            if not clips:
                self.error.emit("No clips to export")
                return

            # Find total duration
            total_duration = max(
                c["start"] + c["duration"] for c in clips
            )
            total_frames = int(total_duration * self.fps)

            # Open video sources
            video_sources = {}
            for clip in clips:
                path = clip.get("source_path", "")
                if path and path not in video_sources and os.path.exists(path):
                    video_sources[path] = cv2.VideoCapture(path)

            # Determine resolution from first video clip
            width, height = 1920, 1080
            if self.resolution:
                width, height = self.resolution
            else:
                for cap in video_sources.values():
                    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                    if w > 0 and h > 0:
                        width, height = w, h
                        break

            # Build overlay objects from clip properties
            overlays = self._build_overlays(clips)

            # Start ffmpeg process
            if self.output_format == "gif":
                ffmpeg_cmd = self._gif_command(width, height)
            else:
                ffmpeg_cmd = self._mp4_command(width, height)

            try:
                process = subprocess.Popen(
                    ffmpeg_cmd,
                    stdin=subprocess.PIPE,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            except FileNotFoundError:
                self.error.emit("FFmpeg not found. Please install FFmpeg and add it to PATH.")
                return

            # Render frame by frame
            for frame_idx in range(total_frames):
                if self._cancelled:
                    process.stdin.close()
                    process.terminate()
                    self.error.emit("Export cancelled")
                    return

                current_time = frame_idx / self.fps
                frame = np.zeros((height, width, 3), dtype=np.uint8)

                # Composite video clips
                for clip in clips:
                    if clip["start"] <= current_time < clip["start"] + clip["duration"]:
                        path = clip.get("source_path", "")
                        if path in video_sources:
                            cap = video_sources[path]
                            clip_time = current_time - clip["start"]
                            source_fps = cap.get(cv2.CAP_PROP_FPS) or self.fps
                            cap.set(cv2.CAP_PROP_POS_FRAMES, int(clip_time * source_fps))
                            ret, clip_frame = cap.read()
                            if ret:
                                clip_frame = cv2.resize(clip_frame, (width, height))
                                frame = clip_frame

                # Apply overlays
                for overlay in overlays:
                    frame = overlay.render(frame, current_time)

                # Convert BGR to RGB for ffmpeg
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                process.stdin.write(frame_rgb.tobytes())

                # Report progress
                self.progress.emit(int((frame_idx + 1) / total_frames * 100))

            process.stdin.close()
            process.wait(timeout=120)

            # Cleanup
            for cap in video_sources.values():
                cap.release()

            # Mux audio if available
            self._mux_audio(clips)

            self.finished.emit(self.output_path)

        except Exception as e:
            self.error.emit(str(e))

    def _mp4_command(self, width, height):
        return [
            "ffmpeg", "-y",
            "-f", "rawvideo",
            "-vcodec", "rawvideo",
            "-s", f"{width}x{height}",
            "-pix_fmt", "rgb24",
            "-r", str(self.fps),
            "-i", "-",
            "-c:v", "libx264",
            "-preset", "medium",
            "-b:v", self.bitrate,
            "-pix_fmt", "yuv420p",
            self.output_path,
        ]

    def _gif_command(self, width, height):
        return [
            "ffmpeg", "-y",
            "-f", "rawvideo",
            "-vcodec", "rawvideo",
            "-s", f"{width}x{height}",
            "-pix_fmt", "rgb24",
            "-r", str(self.fps),
            "-i", "-",
            "-vf", f"fps={min(self.fps, 15)},scale={min(width, 640)}:-1:flags=lanczos",
            self.output_path,
        ]

    def _build_overlays(self, clips):
        overlays = []
        for clip in clips:
            props = clip.get("properties", {})
            if clip.get("clip_type") == "annotation":
                text = props.get("text", "")
                if text:
                    overlay = TextOverlay(
                        text=text,
                        x=props.get("x", 100),
                        y=props.get("y", 100),
                        font_size=props.get("font_size", 32),
                    )
                    overlay.start_time = clip["start"]
                    overlay.duration = clip["duration"]
                    overlays.append(overlay)
        return overlays

    def _mux_audio(self, clips):
        # Find audio from video clips and mux into output
        for clip in clips:
            path = clip.get("source_path", "")
            if not path or not os.path.exists(path):
                continue
            # Check if source has audio
            try:
                temp_out = self.output_path + ".tmp.mp4"
                subprocess.run(
                    [
                        "ffmpeg", "-y",
                        "-i", self.output_path,
                        "-i", path,
                        "-c:v", "copy",
                        "-c:a", "aac",
                        "-map", "0:v:0",
                        "-map", "1:a:0?",
                        "-shortest",
                        temp_out,
                    ],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=120,
                )
                if os.path.exists(temp_out):
                    os.replace(temp_out, self.output_path)
                break  # Only mux first audio source
            except (FileNotFoundError, subprocess.TimeoutExpired):
                break


class Exporter:
    def __init__(self):
        self._thread = None

    def export(self, project_data, output_path, fps=DEFAULT_EXPORT_FPS,
               resolution=None, bitrate=DEFAULT_EXPORT_BITRATE, output_format="mp4"):
        self._thread = ExportThread(
            project_data, output_path, fps, resolution, bitrate, output_format
        )
        return self._thread

    def cancel(self):
        if self._thread:
            self._thread.cancel()
