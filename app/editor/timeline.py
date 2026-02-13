import uuid
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea, QMenu
from PyQt6.QtCore import Qt, pyqtSignal, QRectF, QPointF
from PyQt6.QtGui import QPainter, QColor, QPen, QFont, QBrush, QMouseEvent, QWheelEvent

from app.utils.config import TIMELINE_TRACK_HEIGHT, TIMELINE_PIXELS_PER_SECOND


class TimelineClip:
    def __init__(self, clip_id=None, track=0, start=0.0, duration=5.0,
                 source_path="", clip_type="video", name="Clip", color="#4a90d9"):
        self.id = clip_id or str(uuid.uuid4())
        self.track = track
        self.start = start  # seconds
        self.duration = duration  # seconds
        self.source_path = source_path
        self.clip_type = clip_type  # "video", "audio", "annotation", "effect"
        self.name = name
        self.color = color
        self.properties = {}  # type-specific properties

    @property
    def end(self):
        return self.start + self.duration

    def to_dict(self):
        return {
            "id": self.id, "track": self.track, "start": self.start,
            "duration": self.duration, "source_path": self.source_path,
            "clip_type": self.clip_type, "name": self.name,
            "color": self.color, "properties": self.properties,
        }

    @classmethod
    def from_dict(cls, data):
        clip = cls(
            clip_id=data["id"], track=data["track"], start=data["start"],
            duration=data["duration"], source_path=data.get("source_path", ""),
            clip_type=data.get("clip_type", "video"), name=data.get("name", "Clip"),
            color=data.get("color", "#4a90d9"),
        )
        clip.properties = data.get("properties", {})
        return clip


class Track:
    def __init__(self, name="Track", track_type="video", muted=False, locked=False):
        self.name = name
        self.track_type = track_type  # "video", "audio", "annotation"
        self.muted = muted
        self.locked = locked


class TimelineWidget(QWidget):
    playhead_moved = pyqtSignal(float)  # current time in seconds
    clip_selected = pyqtSignal(object)  # TimelineClip or None
    clips_changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(200)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAcceptDrops(True)

        self.tracks = [
            Track("Video 1", "video"),
            Track("Audio 1", "audio"),
            Track("Annotations", "annotation"),
        ]
        self.clips = []
        self.playhead_time = 0.0
        self.pixels_per_second = TIMELINE_PIXELS_PER_SECOND
        self.track_height = TIMELINE_TRACK_HEIGHT

        self._selected_clip = None
        self._dragging_clip = None
        self._drag_offset = 0.0
        self._dragging_playhead = False
        self._header_width = 100
        self._ruler_height = 30

    @property
    def total_duration(self):
        if not self.clips:
            return 10.0
        return max(c.end for c in self.clips) + 5.0

    def add_clip(self, clip):
        self.clips.append(clip)
        self.clips_changed.emit()
        self.update()

    def remove_clip(self, clip_id):
        self.clips = [c for c in self.clips if c.id != clip_id]
        if self._selected_clip and self._selected_clip.id == clip_id:
            self._selected_clip = None
            self.clip_selected.emit(None)
        self.clips_changed.emit()
        self.update()

    def _time_to_x(self, t):
        return self._header_width + t * self.pixels_per_second

    def _x_to_time(self, x):
        return max(0, (x - self._header_width) / self.pixels_per_second)

    def _track_y(self, track_index):
        return self._ruler_height + track_index * self.track_height

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()

        # Background
        painter.fillRect(0, 0, w, h, QColor("#1e1e2e"))

        # Ruler
        painter.fillRect(0, 0, w, self._ruler_height, QColor("#2a2a3e"))
        painter.setPen(QPen(QColor("#888"), 1))
        painter.setFont(QFont("Consolas", 8))
        step = max(1, int(50 / self.pixels_per_second))
        t = 0
        while t <= self.total_duration:
            x = self._time_to_x(t)
            if x > w:
                break
            painter.drawLine(int(x), 20, int(x), self._ruler_height)
            mins, secs = divmod(int(t), 60)
            painter.drawText(int(x) + 2, 15, f"{mins}:{secs:02d}")
            t += step

        # Track headers
        for i, track in enumerate(self.tracks):
            y = self._track_y(i)
            painter.fillRect(0, y, self._header_width, self.track_height, QColor("#252538"))
            painter.setPen(QPen(QColor("#ccc"), 1))
            painter.drawText(5, y + self.track_height // 2 + 4, track.name)
            # Track separator
            painter.setPen(QPen(QColor("#333"), 1))
            painter.drawLine(0, y + self.track_height, w, y + self.track_height)

        # Clips
        for clip in self.clips:
            x = self._time_to_x(clip.start)
            clip_w = clip.duration * self.pixels_per_second
            y = self._track_y(clip.track) + 4
            clip_h = self.track_height - 8

            color = QColor(clip.color)
            if clip == self._selected_clip:
                color = color.lighter(130)

            painter.setBrush(QBrush(color))
            painter.setPen(QPen(color.darker(150), 1))
            painter.drawRoundedRect(QRectF(x, y, clip_w, clip_h), 4, 4)

            # Clip label
            painter.setPen(QPen(QColor("#fff"), 1))
            painter.setFont(QFont("Segoe UI", 8))
            text_rect = QRectF(x + 4, y, clip_w - 8, clip_h)
            painter.drawText(text_rect, Qt.AlignmentFlag.AlignVCenter, clip.name)

        # Playhead
        px = self._time_to_x(self.playhead_time)
        painter.setPen(QPen(QColor("#ff4444"), 2))
        painter.drawLine(int(px), 0, int(px), h)
        # Playhead triangle
        painter.setBrush(QBrush(QColor("#ff4444")))
        painter.drawPolygon([
            QPointF(px - 6, 0), QPointF(px + 6, 0), QPointF(px, 10)
        ])

        painter.end()

    def mousePressEvent(self, event: QMouseEvent):
        pos = event.position()
        x, y = pos.x(), pos.y()

        # Check playhead drag (ruler area)
        if y < self._ruler_height:
            self._dragging_playhead = True
            self.playhead_time = self._x_to_time(x)
            self.playhead_moved.emit(self.playhead_time)
            self.update()
            return

        # Check clip click
        clicked_clip = self._clip_at(x, y)
        if clicked_clip:
            self._selected_clip = clicked_clip
            self._dragging_clip = clicked_clip
            self._drag_offset = self._x_to_time(x) - clicked_clip.start
            self.clip_selected.emit(clicked_clip)
        else:
            self._selected_clip = None
            self.clip_selected.emit(None)

        self.update()

    def mouseMoveEvent(self, event: QMouseEvent):
        pos = event.position()
        x = pos.x()

        if self._dragging_playhead:
            self.playhead_time = self._x_to_time(x)
            self.playhead_moved.emit(self.playhead_time)
            self.update()
        elif self._dragging_clip:
            new_start = max(0, self._x_to_time(x) - self._drag_offset)
            self._dragging_clip.start = new_start
            self.clips_changed.emit()
            self.update()

    def mouseReleaseEvent(self, event):
        self._dragging_playhead = False
        self._dragging_clip = None

    def wheelEvent(self, event: QWheelEvent):
        delta = event.angleDelta().y()
        if delta > 0:
            self.pixels_per_second = min(500, self.pixels_per_second * 1.2)
        else:
            self.pixels_per_second = max(10, self.pixels_per_second / 1.2)
        self.update()

    def contextMenuEvent(self, event):
        clip = self._clip_at(event.pos().x(), event.pos().y())
        if clip:
            menu = QMenu(self)
            delete_action = menu.addAction("Delete Clip")
            action = menu.exec(event.globalPos())
            if action == delete_action:
                self.remove_clip(clip.id)

    def _clip_at(self, x, y):
        for clip in reversed(self.clips):
            cx = self._time_to_x(clip.start)
            cw = clip.duration * self.pixels_per_second
            cy = self._track_y(clip.track) + 4
            ch = self.track_height - 8
            if cx <= x <= cx + cw and cy <= y <= cy + ch:
                return clip
        return None

    def dragEnterEvent(self, event):
        if event.mimeData().hasText():
            event.acceptProposedAction()

    def dropEvent(self, event):
        pos = event.position()
        time_pos = self._x_to_time(pos.x())
        track_index = int((pos.y() - self._ruler_height) / self.track_height)
        track_index = max(0, min(track_index, len(self.tracks) - 1))

        source_path = event.mimeData().text()
        clip = TimelineClip(
            track=track_index,
            start=time_pos,
            duration=5.0,
            source_path=source_path,
            name=source_path.split("/")[-1].split("\\")[-1],
        )
        self.add_clip(clip)

    def get_clips_data(self):
        return [c.to_dict() for c in self.clips]

    def load_clips_data(self, data):
        self.clips = [TimelineClip.from_dict(d) for d in data]
        self.update()
