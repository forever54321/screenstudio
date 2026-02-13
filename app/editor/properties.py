from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QLineEdit, QDoubleSpinBox,
    QColorDialog, QPushButton, QFormLayout, QComboBox, QGroupBox,
    QSpinBox, QHBoxLayout,
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor


class PropertiesPanel(QWidget):
    property_changed = pyqtSignal(str, object)  # key, value

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_clip = None
        self._setup_ui()

    def _setup_ui(self):
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(4, 4, 4, 4)

        header = QLabel("Properties")
        header.setStyleSheet("font-weight: bold; color: #e0e0e0; font-size: 13px;")
        self._layout.addWidget(header)

        self._no_selection_label = QLabel("Select a clip to edit properties")
        self._no_selection_label.setStyleSheet("color: #888;")
        self._no_selection_label.setWordWrap(True)
        self._layout.addWidget(self._no_selection_label)

        # Clip properties form (hidden by default)
        self._form_widget = QWidget()
        form_layout = QVBoxLayout(self._form_widget)

        # Basic properties
        basic_group = QGroupBox("Clip")
        basic_form = QFormLayout(basic_group)

        self._name_edit = QLineEdit()
        self._name_edit.textChanged.connect(lambda v: self._update_property("name", v))
        basic_form.addRow("Name:", self._name_edit)

        self._start_spin = QDoubleSpinBox()
        self._start_spin.setRange(0, 9999)
        self._start_spin.setDecimals(2)
        self._start_spin.setSuffix(" s")
        self._start_spin.valueChanged.connect(lambda v: self._update_property("start", v))
        basic_form.addRow("Start:", self._start_spin)

        self._duration_spin = QDoubleSpinBox()
        self._duration_spin.setRange(0.1, 9999)
        self._duration_spin.setDecimals(2)
        self._duration_spin.setSuffix(" s")
        self._duration_spin.valueChanged.connect(lambda v: self._update_property("duration", v))
        basic_form.addRow("Duration:", self._duration_spin)

        color_row = QHBoxLayout()
        self._color_btn = QPushButton()
        self._color_btn.setFixedSize(30, 20)
        self._color_btn.clicked.connect(self._pick_color)
        color_row.addWidget(self._color_btn)
        color_row.addStretch()
        basic_form.addRow("Color:", color_row)

        form_layout.addWidget(basic_group)

        # Text properties (shown for annotation clips)
        self._text_group = QGroupBox("Text")
        text_form = QFormLayout(self._text_group)

        self._text_edit = QLineEdit()
        self._text_edit.textChanged.connect(lambda v: self._update_clip_prop("text", v))
        text_form.addRow("Text:", self._text_edit)

        self._font_size_spin = QSpinBox()
        self._font_size_spin.setRange(8, 200)
        self._font_size_spin.setValue(24)
        self._font_size_spin.valueChanged.connect(lambda v: self._update_clip_prop("font_size", v))
        text_form.addRow("Font Size:", self._font_size_spin)

        form_layout.addWidget(self._text_group)

        # Effect properties
        self._effect_group = QGroupBox("Effect")
        effect_form = QFormLayout(self._effect_group)

        self._effect_type = QComboBox()
        self._effect_type.addItems(["None", "Fade In", "Fade Out", "Zoom", "Pan"])
        self._effect_type.currentTextChanged.connect(lambda v: self._update_clip_prop("effect_type", v))
        effect_form.addRow("Type:", self._effect_type)

        self._intensity_spin = QDoubleSpinBox()
        self._intensity_spin.setRange(0, 10)
        self._intensity_spin.setDecimals(1)
        self._intensity_spin.setValue(1.0)
        self._intensity_spin.valueChanged.connect(lambda v: self._update_clip_prop("intensity", v))
        effect_form.addRow("Intensity:", self._intensity_spin)

        form_layout.addWidget(self._effect_group)
        form_layout.addStretch()

        self._form_widget.hide()
        self._layout.addWidget(self._form_widget)
        self._layout.addStretch()

    def set_clip(self, clip):
        self._current_clip = clip
        if clip is None:
            self._form_widget.hide()
            self._no_selection_label.show()
            return

        self._no_selection_label.hide()
        self._form_widget.show()

        # Block signals while loading
        for w in (self._name_edit, self._start_spin, self._duration_spin):
            w.blockSignals(True)

        self._name_edit.setText(clip.name)
        self._start_spin.setValue(clip.start)
        self._duration_spin.setValue(clip.duration)
        self._color_btn.setStyleSheet(f"background: {clip.color};")

        # Show/hide type-specific groups
        self._text_group.setVisible(clip.clip_type == "annotation")
        self._effect_group.setVisible(clip.clip_type == "effect")

        if clip.clip_type == "annotation":
            self._text_edit.blockSignals(True)
            self._text_edit.setText(clip.properties.get("text", ""))
            self._font_size_spin.setValue(clip.properties.get("font_size", 24))
            self._text_edit.blockSignals(False)

        for w in (self._name_edit, self._start_spin, self._duration_spin):
            w.blockSignals(False)

    def _update_property(self, key, value):
        if self._current_clip:
            setattr(self._current_clip, key, value)
            self.property_changed.emit(key, value)

    def _update_clip_prop(self, key, value):
        if self._current_clip:
            self._current_clip.properties[key] = value
            self.property_changed.emit(key, value)

    def _pick_color(self):
        color = QColorDialog.getColor(
            QColor(self._current_clip.color) if self._current_clip else QColor("#4a90d9"),
            self
        )
        if color.isValid():
            hex_color = color.name()
            self._color_btn.setStyleSheet(f"background: {hex_color};")
            if self._current_clip:
                self._current_clip.color = hex_color
                self.property_changed.emit("color", hex_color)
