from PyQt6 import uic
from PyQt6.QtWidgets import QCheckBox, QDialog, QLineEdit

from src.converter.settings import SETTING_RANGES

from . import UI_RESOURCES


def setNumber(field, key, default):
    minimum, maximum = SETTING_RANGES[key]
    field.setRange(minimum if default is not None else -1, maximum)
    field.setValue(default if default is not None else -1)


class SettingsDialog(QDialog):
    def __init__(self, defaults, parent):
        super().__init__(parent)
        self.initUI(defaults)

    def initUI(self, defaults):
        uic.loadUi(str(UI_RESOURCES / "settings_dialog.ui"), self)
        self.fields = (
            self.per_frame,
            self.min_detail,
            self.resolution,
            self.colors,
            self.tolerance,
            self.fps,
            self.start,
            self.duration,
            self.split,
            self.max_frames,
            self.loop,
            self.width,
            self.height,
            self.bottom,
            self.background,
            self.title,
        )

        for field in self.fields:
            key = field.objectName()
            default = getattr(defaults, key)
            if isinstance(field, QCheckBox):
                field.setChecked(default)
            elif isinstance(field, QLineEdit):
                field.setText(default)
            else:
                setNumber(field, key, default)

        self.primary.clicked.connect(self.accept)

    def values(self):
        values = {}
        for field in self.fields:
            key = field.objectName()
            if isinstance(field, QCheckBox):
                values[key] = field.isChecked()
            elif isinstance(field, QLineEdit):
                values[key] = field.text()
            else:
                values[key] = field.value()

        if values["fps"] < 0:
            values["fps"] = None
        return values
