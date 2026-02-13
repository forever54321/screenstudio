import cv2
import numpy as np
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QSlider, QLabel,
    QGraphicsScene, QGraphicsView, QGraphicsPixmapItem, QGraphicsTextItem,
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QRectF
from PyQt6.QtGui import QPixmap, QImage, QPainter, QColor, QFont


class CanvasWidget(QWidget):
    time_changed = pyqtSignal(float)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_time = 0.0
        self._playing = False
        self._video_cap = None
        self._video_path = None
        self._fps = 30
        self._duration = 0.0

        self._setup_ui()

        self._play_timer = QTimer()
        self._play_timer.setInterval(int(1000 / self._fps))
        self._play_timer.timeout.connect(self._advance_frame)

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Graphics view
        self._scene = QGraphicsScene()
        self._scene.setBackgroundBrush(QColor("#1a1a2e"))
        self._view = QGraphicsView(self._scene)
        self._view.setRenderHint(QPainter.RenderHint.Antialiasing)
        self._view.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        self._view.setDragMode(QGraphicsView.DragMode.NoDrag)
        layout.addWidget(self._view)

        self._pixmap_item = QGraphicsPixmapItem()
        self._scene.addItem(self._pixmap_item)

        # Playback controls
        controls = QHBoxLayout()
        self._play_btn = QPushButton("Play")
        self._play_btn.setFixedWidth(60)
        self._play_btn.clicked.connect(self._toggle_play)
        controls.addWidget(self._play_btn)

        self._time_slider = QSlider(Qt.Orientation.Horizontal)
        self._time_slider.setRange(0, 1000)
        self._time_slider.valueChanged.connect(self._on_slider_changed)
        controls.addWidget(self._time_slider)

        self._time_label = QLabel("0:00 / 0:00")
        self._time_label.setStyleSheet("color: #aaa; font-family: monospace;")
        controls.addWidget(self._time_label)

        layout.addLayout(controls)

    def load_video(self, path):
        self._video_path = path
        if self._video_cap:
            self._video_cap.release()
        self._video_cap = cv2.VideoCapture(path)
        self._fps = self._video_cap.get(cv2.CAP_PROP_FPS) or 30
        frame_count = self._video_cap.get(cv2.CAP_PROP_FRAME_COUNT)
        self._duration = frame_count / self._fps if self._fps > 0 else 0
        self._play_timer.setInterval(int(1000 / self._fps))
        self._current_time = 0.0
        self._seek(0)

    def _seek(self, time_sec):
        if not self._video_cap:
            return
        self._current_time = max(0, min(time_sec, self._duration))
        frame_num = int(self._current_time * self._fps)
        self._video_cap.set(cv2.CAP_PROP_POS_FRAMES, frame_num)
        ret, frame = self._video_cap.read()
        if ret:
            self._display_frame(frame)
        self._update_time_display()

    def _display_frame(self, frame):
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = frame_rgb.shape
        qimg = QImage(frame_rgb.data, w, h, ch * w, QImage.Format.Format_RGB888)
        pixmap = QPixmap.fromImage(qimg)
        self._pixmap_item.setPixmap(pixmap)
        self._view.fitInView(self._pixmap_item, Qt.AspectRatioMode.KeepAspectRatio)

    def _toggle_play(self):
        if self._playing:
            self._playing = False
            self._play_timer.stop()
            self._play_btn.setText("Play")
        else:
            if not self._video_cap:
                return
            self._playing = True
            self._play_timer.start()
            self._play_btn.setText("Pause")

    def _advance_frame(self):
        if not self._video_cap:
            return
        ret, frame = self._video_cap.read()
        if ret:
            self._current_time += 1.0 / self._fps
            self._display_frame(frame)
            self._update_time_display()
            self.time_changed.emit(self._current_time)
        else:
            self._toggle_play()
            self._seek(0)

    def _on_slider_changed(self, value):
        if self._playing:
            return
        time_sec = (value / 1000.0) * self._duration
        self._seek(time_sec)
        self.time_changed.emit(self._current_time)

    def _update_time_display(self):
        cm, cs = divmod(int(self._current_time), 60)
        dm, ds = divmod(int(self._duration), 60)
        self._time_label.setText(f"{cm}:{cs:02d} / {dm}:{ds:02d}")
        if self._duration > 0:
            slider_val = int((self._current_time / self._duration) * 1000)
            self._time_slider.blockSignals(True)
            self._time_slider.setValue(slider_val)
            self._time_slider.blockSignals(False)

    def seek_to(self, time_sec):
        self._seek(time_sec)

    def set_overlay_text(self, text, x=50, y=50, font_size=24, color="#ffffff"):
        # Remove existing text overlays
        for item in self._scene.items():
            if isinstance(item, QGraphicsTextItem):
                self._scene.removeItem(item)

        if text:
            text_item = QGraphicsTextItem(text)
            text_item.setDefaultTextColor(QColor(color))
            text_item.setFont(QFont("Segoe UI", font_size))
            text_item.setPos(x, y)
            text_item.setFlag(QGraphicsTextItem.GraphicsItemFlag.ItemIsMovable)
            text_item.setFlag(QGraphicsTextItem.GraphicsItemFlag.ItemIsSelectable)
            self._scene.addItem(text_item)

    def cleanup(self):
        if self._video_cap:
            self._video_cap.release()
