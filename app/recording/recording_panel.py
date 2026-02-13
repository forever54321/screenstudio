from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QCheckBox,
    QLabel, QComboBox, QGroupBox, QProgressBar, QFrame,
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer, QRect
from PyQt6.QtGui import QPainter, QColor, QPen

from app.recording.recorder import Recorder


class RegionSelector(QWidget):
    """Transparent overlay for selecting a screen region."""
    region_selected = pyqtSignal(dict)

    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowState(Qt.WindowState.WindowFullScreen)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self._start = None
        self._end = None

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(0, 0, 0, 80))
        if self._start and self._end:
            rect = QRect(self._start, self._end).normalized()
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
            painter.fillRect(rect, Qt.GlobalColor.transparent)
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
            pen = QPen(QColor(0, 150, 255), 2)
            painter.setPen(pen)
            painter.drawRect(rect)

    def mousePressEvent(self, event):
        self._start = event.pos()
        self._end = event.pos()

    def mouseMoveEvent(self, event):
        self._end = event.pos()
        self.update()

    def mouseReleaseEvent(self, event):
        self._end = event.pos()
        if self._start and self._end:
            rect = QRect(self._start, self._end).normalized()
            if rect.width() > 10 and rect.height() > 10:
                self.region_selected.emit({
                    "left": rect.x(),
                    "top": rect.y(),
                    "width": rect.width(),
                    "height": rect.height(),
                })
        self.close()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.close()


class RecordingPanel(QWidget):
    recording_finished = pyqtSignal(str)  # output file path

    def __init__(self, parent=None):
        super().__init__(parent)
        self.recorder = Recorder()
        self.recorder.recording_stopped.connect(self._on_recording_stopped)
        self._region = None
        self._duration = 0.0
        self._region_selector = None

        self._setup_ui()

        # Timer for updating audio level and duration
        self._update_timer = QTimer()
        self._update_timer.setInterval(100)
        self._update_timer.timeout.connect(self._update_display)

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)

        # Title
        title = QLabel("Screen Recording")
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #e0e0e0;")
        layout.addWidget(title)

        # Capture region group
        region_group = QGroupBox("Capture Region")
        region_layout = QHBoxLayout(region_group)
        self._region_combo = QComboBox()
        self._region_combo.addItems(["Full Screen", "Select Region"])
        self._region_combo.currentIndexChanged.connect(self._on_region_changed)
        region_layout.addWidget(self._region_combo)
        self._region_label = QLabel("Full screen")
        self._region_label.setStyleSheet("color: #aaa;")
        region_layout.addWidget(self._region_label)
        layout.addWidget(region_group)

        # Source toggles
        source_group = QGroupBox("Sources")
        source_layout = QVBoxLayout(source_group)
        self._mic_check = QCheckBox("Microphone")
        self._mic_check.setChecked(True)
        self._webcam_check = QCheckBox("Webcam")
        self._webcam_check.setChecked(False)
        source_layout.addWidget(self._mic_check)
        source_layout.addWidget(self._webcam_check)
        layout.addWidget(source_group)

        # Audio level meter
        level_group = QGroupBox("Audio Level")
        level_layout = QVBoxLayout(level_group)
        self._level_bar = QProgressBar()
        self._level_bar.setRange(0, 100)
        self._level_bar.setValue(0)
        self._level_bar.setTextVisible(False)
        self._level_bar.setFixedHeight(12)
        self._level_bar.setStyleSheet("""
            QProgressBar { background: #333; border-radius: 4px; }
            QProgressBar::chunk { background: qlineargradient(x1:0, x2:1, stop:0 #4caf50, stop:0.7 #ffeb3b, stop:1 #f44336); border-radius: 4px; }
        """)
        level_layout.addWidget(self._level_bar)
        layout.addWidget(level_group)

        # Duration display
        self._duration_label = QLabel("00:00.0")
        self._duration_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._duration_label.setStyleSheet("font-size: 32px; font-weight: bold; color: #e0e0e0; font-family: monospace;")
        layout.addWidget(self._duration_label)

        # Control buttons
        btn_layout = QHBoxLayout()
        self._record_btn = QPushButton("Record")
        self._record_btn.setStyleSheet("background: #f44336; color: white; font-size: 16px; padding: 10px 24px; border-radius: 6px;")
        self._record_btn.clicked.connect(self._toggle_recording)

        self._pause_btn = QPushButton("Pause")
        self._pause_btn.setEnabled(False)
        self._pause_btn.setStyleSheet("font-size: 14px; padding: 10px 16px; border-radius: 6px;")
        self._pause_btn.clicked.connect(self._toggle_pause)

        btn_layout.addWidget(self._record_btn)
        btn_layout.addWidget(self._pause_btn)
        layout.addLayout(btn_layout)

        layout.addStretch()

    def _on_region_changed(self, index):
        if index == 1:  # Select Region
            self._region_selector = RegionSelector()
            self._region_selector.region_selected.connect(self._on_region_selected)
            self._region_selector.show()
        else:
            self._region = None
            self._region_label.setText("Full screen")

    def _on_region_selected(self, region):
        self._region = region
        self._region_label.setText(f"{region['width']}x{region['height']} at ({region['left']},{region['top']})")

    def _toggle_recording(self):
        if not self.recorder.is_recording:
            self._start_recording()
        else:
            self._stop_recording()

    def _start_recording(self):
        self.recorder.set_region(self._region)
        self.recorder.set_record_webcam(self._webcam_check.isChecked())
        self.recorder.set_record_audio(self._mic_check.isChecked())
        self.recorder.duration_updated.connect(self._on_duration_update)
        self.recorder.start()

        self._record_btn.setText("Stop")
        self._record_btn.setStyleSheet("background: #666; color: white; font-size: 16px; padding: 10px 24px; border-radius: 6px;")
        self._pause_btn.setEnabled(True)
        self._region_combo.setEnabled(False)
        self._mic_check.setEnabled(False)
        self._webcam_check.setEnabled(False)
        self._update_timer.start()

    def _stop_recording(self):
        self._update_timer.stop()
        self.recorder.stop()
        self._reset_ui()

    def _reset_ui(self):
        self._record_btn.setText("Record")
        self._record_btn.setStyleSheet("background: #f44336; color: white; font-size: 16px; padding: 10px 24px; border-radius: 6px;")
        self._pause_btn.setEnabled(False)
        self._pause_btn.setText("Pause")
        self._region_combo.setEnabled(True)
        self._mic_check.setEnabled(True)
        self._webcam_check.setEnabled(True)

    def _toggle_pause(self):
        if self._pause_btn.text() == "Pause":
            self.recorder.pause()
            self._pause_btn.setText("Resume")
        else:
            self.recorder.resume()
            self._pause_btn.setText("Pause")

    def _on_duration_update(self, seconds):
        self._duration = seconds

    def _update_display(self):
        mins = int(self._duration) // 60
        secs = self._duration % 60
        self._duration_label.setText(f"{mins:02d}:{secs:04.1f}")
        level = int(self.recorder.get_audio_level() * 100)
        self._level_bar.setValue(level)

    def _on_recording_stopped(self, path):
        if path:
            self.recording_finished.emit(path)
