import os
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QListWidget, QListWidgetItem, QPushButton,
    QFileDialog, QLabel, QAbstractItemView,
)
from PyQt6.QtCore import Qt, QMimeData, pyqtSignal
from PyQt6.QtGui import QDrag, QIcon, QPixmap, QPainter, QColor

from app.utils.config import VIDEO_EXTENSIONS, AUDIO_EXTENSIONS, IMAGE_EXTENSIONS


class MediaBin(QWidget):
    media_double_clicked = pyqtSignal(str)  # file path

    def __init__(self, parent=None):
        super().__init__(parent)
        self._files = []
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)

        header = QLabel("Media Bin")
        header.setStyleSheet("font-weight: bold; color: #e0e0e0; font-size: 13px;")
        layout.addWidget(header)

        self._list = DraggableListWidget()
        self._list.setDragEnabled(True)
        self._list.setDefaultDropAction(Qt.DropAction.CopyAction)
        self._list.itemDoubleClicked.connect(self._on_double_click)
        layout.addWidget(self._list)

        import_btn = QPushButton("Import Media")
        import_btn.clicked.connect(self._import_media)
        layout.addWidget(import_btn)

    def _import_media(self):
        all_exts = " ".join(f"*{e}" for e in VIDEO_EXTENSIONS + AUDIO_EXTENSIONS + IMAGE_EXTENSIONS)
        files, _ = QFileDialog.getOpenFileNames(
            self, "Import Media", "", f"Media Files ({all_exts});;All Files (*)"
        )
        for f in files:
            self.add_file(f)

    def add_file(self, path):
        if path in self._files:
            return
        self._files.append(path)
        name = os.path.basename(path)
        item = QListWidgetItem(self._get_icon(path), name)
        item.setData(Qt.ItemDataRole.UserRole, path)
        item.setToolTip(path)
        self._list.addItem(item)

    def _get_icon(self, path):
        ext = os.path.splitext(path)[1].lower()
        size = 16
        pixmap = QPixmap(size, size)
        if ext in VIDEO_EXTENSIONS:
            pixmap.fill(QColor("#4a90d9"))
        elif ext in AUDIO_EXTENSIONS:
            pixmap.fill(QColor("#4caf50"))
        elif ext in IMAGE_EXTENSIONS:
            pixmap.fill(QColor("#ff9800"))
        else:
            pixmap.fill(QColor("#888"))
        return QIcon(pixmap)

    def _on_double_click(self, item):
        path = item.data(Qt.ItemDataRole.UserRole)
        if path:
            self.media_double_clicked.emit(path)

    def get_files(self):
        return list(self._files)

    def load_files(self, file_list):
        self._list.clear()
        self._files = []
        for f in file_list:
            if os.path.exists(f):
                self.add_file(f)


class DraggableListWidget(QListWidget):
    def startDrag(self, supportedActions):
        item = self.currentItem()
        if not item:
            return
        path = item.data(Qt.ItemDataRole.UserRole)
        drag = QDrag(self)
        mime = QMimeData()
        mime.setText(path)
        drag.setMimeData(mime)
        drag.exec(Qt.DropAction.CopyAction)
