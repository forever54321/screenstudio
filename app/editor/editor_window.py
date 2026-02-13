import os
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QSplitter, QPushButton,
)
from PyQt6.QtCore import Qt

from app.editor.canvas import CanvasWidget
from app.editor.timeline import TimelineWidget, TimelineClip
from app.editor.media_bin import MediaBin
from app.editor.properties import PropertiesPanel
from app.utils.config import VIDEO_EXTENSIONS


class EditorWindow(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
        self._connect_signals()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Main splitter (vertical): top area + timeline
        main_splitter = QSplitter(Qt.Orientation.Vertical)

        # Top area splitter (horizontal): media_bin | canvas | properties
        top_splitter = QSplitter(Qt.Orientation.Horizontal)

        self.media_bin = MediaBin()
        self.media_bin.setMinimumWidth(180)
        self.media_bin.setMaximumWidth(300)
        top_splitter.addWidget(self.media_bin)

        self.canvas = CanvasWidget()
        top_splitter.addWidget(self.canvas)

        self.properties = PropertiesPanel()
        self.properties.setMinimumWidth(200)
        self.properties.setMaximumWidth(320)
        top_splitter.addWidget(self.properties)

        top_splitter.setSizes([200, 600, 220])
        main_splitter.addWidget(top_splitter)

        # Timeline
        self.timeline = TimelineWidget()
        self.timeline.setMinimumHeight(180)
        main_splitter.addWidget(self.timeline)

        main_splitter.setSizes([500, 200])
        layout.addWidget(main_splitter)

    def _connect_signals(self):
        self.media_bin.media_double_clicked.connect(self._on_media_open)
        self.timeline.clip_selected.connect(self._on_clip_selected)
        self.timeline.playhead_moved.connect(self.canvas.seek_to)
        self.canvas.time_changed.connect(self._on_canvas_time_changed)
        self.properties.property_changed.connect(self._on_property_changed)

    def _on_media_open(self, path):
        ext = os.path.splitext(path)[1].lower()
        if ext in VIDEO_EXTENSIONS:
            self.canvas.load_video(path)

    def _on_clip_selected(self, clip):
        self.properties.set_clip(clip)
        if clip and clip.source_path:
            ext = os.path.splitext(clip.source_path)[1].lower()
            if ext in VIDEO_EXTENSIONS:
                self.canvas.load_video(clip.source_path)

    def _on_canvas_time_changed(self, time_sec):
        self.timeline.playhead_time = time_sec
        self.timeline.update()

    def _on_property_changed(self, key, value):
        self.timeline.update()

    def add_recording(self, path):
        self.media_bin.add_file(path)
        # Auto-add to timeline
        clip = TimelineClip(
            track=0, start=0, source_path=path,
            name=os.path.basename(path), clip_type="video",
        )
        # Estimate duration from video
        import cv2
        cap = cv2.VideoCapture(path)
        fps = cap.get(cv2.CAP_PROP_FPS) or 30
        frames = cap.get(cv2.CAP_PROP_FRAME_COUNT)
        cap.release()
        clip.duration = frames / fps if fps > 0 else 5.0

        self.timeline.add_clip(clip)
        self.canvas.load_video(path)

    def get_project_data(self):
        return {
            "media_files": self.media_bin.get_files(),
            "clips": self.timeline.get_clips_data(),
        }

    def load_project_data(self, data):
        self.media_bin.load_files(data.get("media_files", []))
        self.timeline.load_clips_data(data.get("clips", []))

    def cleanup(self):
        self.canvas.cleanup()
