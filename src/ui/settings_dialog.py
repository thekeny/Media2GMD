from PyQt6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from src.converter.settings import SETTING_RANGES


def number_input(key, default, *, decimals=0):
    minimum, maximum = SETTING_RANGES[key]

    if decimals:
        field = QDoubleSpinBox()
        field.setDecimals(decimals)
    else:
        field = QSpinBox()

    field.setRange(minimum if default is not None else -1, maximum)
    field.setValue(default if default is not None else -1)
    return field


class SettingsDialog(QDialog):
    def __init__(self, defaults, parent):
        super().__init__(parent)
        self.setModal(True)
        self.resize(490, 395)
        self.setWindowTitle("Advanced settings")

        self.defaults = defaults
        self.fields = {}

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)
        root.setSpacing(14)

        self.tabs = QTabWidget()
        root.addWidget(self.tabs)
        self._quality_tab()
        self._timing_tab()
        self._scene_tab()

        actions = QHBoxLayout()
        actions.addStretch()
        done = QPushButton("Done", objectName="primary")
        done.setDefault(True)
        done.clicked.connect(self.accept)
        actions.addWidget(done)
        root.addLayout(actions)

    def _tab(self, title):
        panel = QWidget()
        form = QFormLayout(panel)
        form.setContentsMargins(16, 16, 16, 16)
        form.setHorizontalSpacing(18)
        form.setVerticalSpacing(9)
        form.setFieldGrowthPolicy(
            QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow
        )
        self.tabs.addTab(panel, title)
        return form

    def _add_field(self, form, key, field, label):
        self.fields[key] = field
        caption = QLabel(label)
        caption.setBuddy(field)
        form.addRow(caption, field)

    def _number(
        self, form, key, label, *, decimals=0, special="", hint="",
    ):
        field = number_input(
            key, getattr(self.defaults, key), decimals=decimals
        )
        self._add_field(form, key, field, label)

        if special:
            field.setSpecialValueText(special)
        if hint:
            field.setToolTip(hint)

    def _check(self, form, key, label):
        field = QCheckBox(label)
        field.setChecked(getattr(self.defaults, key))
        self.fields[key] = field
        form.addRow(field)

    def _text(self, form, key, label, placeholder=""):
        field = QLineEdit(getattr(self.defaults, key))
        self._add_field(form, key, field, label)
        field.setPlaceholderText(placeholder)

    def _quality_tab(self):
        form = self._tab("Quality")
        self._number(form, "per_frame", "Objects per frame")
        self._number(
            form,
            "min_detail",
            "Object reserve per frame",
            hint="A larger reserve means fewer frames with more detail.",
        )

        self._number(form, "resolution", "Grid size on the long side")
        self._number(form, "colors", "Palette colors")
        self._number(
            form,
            "tolerance",
            "Color simplification",
            decimals=1,
            hint="A higher threshold merges more similar shades.",
        )

    def _timing_tab(self):
        form = self._tab("Timing")
        self._number(
            form,
            "fps",
            "Frame rate (fps)",
            decimals=2,
            special="Auto",
            hint="0 uses the source rate. Auto samples video at up to 10 fps.",
        )

        self._number(form, "start", "Start (s)", decimals=3)
        self._number(
            form,
            "duration",
            "Duration (s)",
            decimals=3,
            special="Until the end",
        )
        self._number(
            form,
            "split",
            "Part length (s)",
            decimals=2,
            special="One level",
            hint="Each part becomes a separate level.",
        )
        self._number(form, "max_frames", "Frames per level")

        self._check(form, "loop", "Loop playback")

    def _scene_tab(self):
        form = self._tab("Scene")
        self._number(form, "width", "Width (blocks)", decimals=2)
        self._number(form, "height", "Height (blocks)", decimals=2)
        self._number(form, "bottom", "Bottom margin (blocks)", decimals=2)

        self._text(form, "background", "Background color (HEX)")
        self._text(form, "title", "Level name", "Use the file name")

    def values(self):
        values = {}
        for key, field in self.fields.items():
            if isinstance(field, QCheckBox):
                values[key] = field.isChecked()
            elif isinstance(field, QLineEdit):
                values[key] = field.text()
            else:
                values[key] = field.value()

        if values["fps"] < 0:
            values["fps"] = None
        return values
