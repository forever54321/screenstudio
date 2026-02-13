import json
import os
from PyQt6.QtWidgets import (
    QMainWindow, QStackedWidget, QToolBar, QFileDialog,
    QMessageBox, QProgressDialog, QStatusBar, QWidget,
    QVBoxLayout, QLabel,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction, QKeySequence

from app.recording.recording_panel import RecordingPanel
from app.editor.editor_window import EditorWindow
from app.export.exporter import Exporter
from app.utils.config import APP_NAME, VERSION, PROJECT_EXT


class MainWindow(QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"{APP_NAME} v{VERSION}")
        self.setMinimumSize(1200, 800)
        self._project_path = None
        self._exporter = Exporter()

        self._setup_ui()
        self._setup_menus()
        self._setup_toolbar()
        self._setup_statusbar()
        self._apply_theme()

    def _setup_ui(self):
        self._stack = QStackedWidget()
        self.setCentralWidget(self._stack)

        # Recording mode
        self._recording_panel = RecordingPanel()
        self._recording_panel.recording_finished.connect(self._on_recording_finished)

        recording_container = QWidget()
        rec_layout = QVBoxLayout(recording_container)
        rec_layout.addWidget(self._recording_panel)
        self._stack.addWidget(recording_container)

        # Editor mode
        self._editor = EditorWindow()
        self._stack.addWidget(self._editor)

    def _setup_menus(self):
        menubar = self.menuBar()

        # File menu
        file_menu = menubar.addMenu("&File")

        new_action = QAction("&New Project", self)
        new_action.setShortcut(QKeySequence.StandardKey.New)
        new_action.triggered.connect(self._new_project)
        file_menu.addAction(new_action)

        open_action = QAction("&Open Project...", self)
        open_action.setShortcut(QKeySequence.StandardKey.Open)
        open_action.triggered.connect(self._open_project)
        file_menu.addAction(open_action)

        save_action = QAction("&Save Project", self)
        save_action.setShortcut(QKeySequence.StandardKey.Save)
        save_action.triggered.connect(self._save_project)
        file_menu.addAction(save_action)

        save_as_action = QAction("Save &As...", self)
        save_as_action.setShortcut(QKeySequence("Ctrl+Shift+S"))
        save_as_action.triggered.connect(self._save_project_as)
        file_menu.addAction(save_as_action)

        file_menu.addSeparator()

        export_action = QAction("&Export Video...", self)
        export_action.setShortcut(QKeySequence("Ctrl+E"))
        export_action.triggered.connect(self._export_video)
        file_menu.addAction(export_action)

        export_gif_action = QAction("Export &GIF...", self)
        export_gif_action.triggered.connect(self._export_gif)
        file_menu.addAction(export_gif_action)

        file_menu.addSeparator()

        exit_action = QAction("E&xit", self)
        exit_action.setShortcut(QKeySequence("Alt+F4"))
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # View menu
        view_menu = menubar.addMenu("&View")

        record_mode = QAction("&Recording Mode", self)
        record_mode.setShortcut(QKeySequence("Ctrl+1"))
        record_mode.triggered.connect(lambda: self._switch_mode(0))
        view_menu.addAction(record_mode)

        edit_mode = QAction("&Editor Mode", self)
        edit_mode.setShortcut(QKeySequence("Ctrl+2"))
        edit_mode.triggered.connect(lambda: self._switch_mode(1))
        view_menu.addAction(edit_mode)

    def _setup_toolbar(self):
        toolbar = QToolBar("Main")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        self._record_mode_btn = QAction("Record", self)
        self._record_mode_btn.triggered.connect(lambda: self._switch_mode(0))
        toolbar.addAction(self._record_mode_btn)

        self._edit_mode_btn = QAction("Edit", self)
        self._edit_mode_btn.triggered.connect(lambda: self._switch_mode(1))
        toolbar.addAction(self._edit_mode_btn)

        toolbar.addSeparator()

        import_action = QAction("Import Media", self)
        import_action.triggered.connect(self._import_media)
        toolbar.addAction(import_action)

        export_action = QAction("Export", self)
        export_action.triggered.connect(self._export_video)
        toolbar.addAction(export_action)

    def _setup_statusbar(self):
        self._statusbar = QStatusBar()
        self.setStatusBar(self._statusbar)
        self._statusbar.showMessage("Ready")

    def _apply_theme(self):
        self.setStyleSheet("""
            QMainWindow, QWidget {
                background-color: #1e1e2e;
                color: #e0e0e0;
            }
            QMenuBar {
                background: #2a2a3e;
                color: #e0e0e0;
            }
            QMenuBar::item:selected {
                background: #3a3a5e;
            }
            QMenu {
                background: #2a2a3e;
                color: #e0e0e0;
                border: 1px solid #444;
            }
            QMenu::item:selected {
                background: #3a3a5e;
            }
            QToolBar {
                background: #252538;
                border-bottom: 1px solid #333;
                spacing: 4px;
                padding: 4px;
            }
            QToolBar QToolButton {
                background: #3a3a5e;
                color: #e0e0e0;
                border: 1px solid #444;
                border-radius: 4px;
                padding: 6px 12px;
            }
            QToolBar QToolButton:hover {
                background: #4a4a6e;
            }
            QPushButton {
                background: #3a3a5e;
                color: #e0e0e0;
                border: 1px solid #555;
                border-radius: 4px;
                padding: 6px 14px;
            }
            QPushButton:hover {
                background: #4a4a6e;
            }
            QGroupBox {
                border: 1px solid #444;
                border-radius: 4px;
                margin-top: 8px;
                padding-top: 16px;
                color: #ccc;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 4px;
            }
            QComboBox, QSpinBox, QDoubleSpinBox, QLineEdit {
                background: #2a2a3e;
                color: #e0e0e0;
                border: 1px solid #555;
                border-radius: 3px;
                padding: 4px;
            }
            QCheckBox {
                color: #e0e0e0;
            }
            QSlider::groove:horizontal {
                background: #444;
                height: 6px;
                border-radius: 3px;
            }
            QSlider::handle:horizontal {
                background: #4a90d9;
                width: 14px;
                margin: -4px 0;
                border-radius: 7px;
            }
            QStatusBar {
                background: #252538;
                color: #aaa;
            }
            QListWidget {
                background: #252538;
                color: #e0e0e0;
                border: 1px solid #444;
                border-radius: 3px;
            }
            QListWidget::item:selected {
                background: #3a3a5e;
            }
            QScrollBar:vertical {
                background: #1e1e2e;
                width: 10px;
            }
            QScrollBar::handle:vertical {
                background: #555;
                border-radius: 5px;
            }
        """)

    def _switch_mode(self, index):
        self._stack.setCurrentIndex(index)
        mode = "Recording" if index == 0 else "Editor"
        self._statusbar.showMessage(f"{mode} mode")

    def _on_recording_finished(self, path):
        if path and os.path.exists(path):
            self._editor.add_recording(path)
            self._switch_mode(1)
            self._statusbar.showMessage(f"Recording saved: {os.path.basename(path)}")

    def _import_media(self):
        self._switch_mode(1)
        self._editor.media_bin._import_media()

    def _new_project(self):
        reply = QMessageBox.question(
            self, "New Project", "Create a new project? Unsaved changes will be lost.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self._project_path = None
            self._editor.load_project_data({"media_files": [], "clips": []})
            self._statusbar.showMessage("New project created")

    def _open_project(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Open Project", "", f"ScreenStudio Projects (*{PROJECT_EXT});;All Files (*)"
        )
        if path:
            try:
                with open(path, "r") as f:
                    data = json.load(f)
                self._editor.load_project_data(data)
                self._project_path = path
                self._switch_mode(1)
                self._statusbar.showMessage(f"Opened: {os.path.basename(path)}")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to open project:\n{e}")

    def _save_project(self):
        if self._project_path:
            self._do_save(self._project_path)
        else:
            self._save_project_as()

    def _save_project_as(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Save Project", "", f"ScreenStudio Projects (*{PROJECT_EXT})"
        )
        if path:
            if not path.endswith(PROJECT_EXT):
                path += PROJECT_EXT
            self._do_save(path)

    def _do_save(self, path):
        try:
            data = self._editor.get_project_data()
            with open(path, "w") as f:
                json.dump(data, f, indent=2)
            self._project_path = path
            self._statusbar.showMessage(f"Saved: {os.path.basename(path)}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to save:\n{e}")

    def _export_video(self):
        self._do_export("mp4")

    def _export_gif(self):
        self._do_export("gif")

    def _do_export(self, fmt):
        ext = ".mp4" if fmt == "mp4" else ".gif"
        filter_str = f"{'MP4 Video' if fmt == 'mp4' else 'GIF Animation'} (*{ext})"
        path, _ = QFileDialog.getSaveFileName(self, "Export", "", filter_str)
        if not path:
            return
        if not path.endswith(ext):
            path += ext

        project_data = self._editor.get_project_data()
        thread = self._exporter.export(project_data, path, output_format=fmt)

        progress = QProgressDialog("Exporting...", "Cancel", 0, 100, self)
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        progress.setMinimumDuration(0)

        thread.progress.connect(progress.setValue)
        thread.finished.connect(lambda p: self._on_export_done(p, progress))
        thread.error.connect(lambda e: self._on_export_error(e, progress))
        progress.canceled.connect(self._exporter.cancel)

        thread.start()

    def _on_export_done(self, path, progress):
        progress.close()
        QMessageBox.information(self, "Export Complete", f"Video exported to:\n{path}")
        self._statusbar.showMessage(f"Exported: {os.path.basename(path)}")

    def _on_export_error(self, error, progress):
        progress.close()
        QMessageBox.critical(self, "Export Error", f"Export failed:\n{error}")

    def closeEvent(self, event):
        self._editor.cleanup()
        event.accept()
