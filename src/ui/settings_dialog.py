"""Controls for the converter's advanced settings."""

from functools import partial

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
        self.defaults = defaults
        self.fields = {}
        self._texts = [(self.setWindowTitle, "Расширенные настройки")]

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
        done = QPushButton(objectName="primary")
        self._texts.append((done.setText, "Готово"))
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
        index = self.tabs.addTab(panel, "")
        self._texts.append((partial(self.tabs.setTabText, index), title))
        return form

    def _add_field(self, form, key, field, label):
        self.fields[key] = field
        caption = QLabel()
        caption.setBuddy(field)
        form.addRow(caption, field)
        self._texts.append((caption.setText, label))

    def _number(
        self, form, key, label, *, decimals=0, special="", hint="",
    ):
        field = number_input(
            key, getattr(self.defaults, key), decimals=decimals
        )
        self._add_field(form, key, field, label)
        if special:
            self._texts.append((field.setSpecialValueText, special))
        if hint:
            self._texts.append((field.setToolTip, hint))

    def _check(self, form, key, label):
        field = QCheckBox()
        self._texts.append((field.setText, label))
        field.setChecked(getattr(self.defaults, key))
        self.fields[key] = field
        form.addRow(field)

    def _text(self, form, key, label, placeholder=""):
        field = QLineEdit(getattr(self.defaults, key))
        self._add_field(form, key, field, label)
        if placeholder:
            self._texts.append((field.setPlaceholderText, placeholder))

    def _quality_tab(self):
        form = self._tab("Качество")
        self._number(form, "per_frame", "Объектов на кадр")
        self._number(
            form,
            "min_detail",
            "Резерв объектов на кадр",
            hint="Больший резерв даёт меньше кадров и больше деталей.",
        )
        self._number(form, "resolution", "Сетка по длинной стороне")
        self._number(form, "colors", "Цветов в палитре")
        self._number(
            form,
            "tolerance",
            "Упрощение цветов",
            decimals=1,
            hint="Чем выше порог, тем больше близких оттенков объединяется.",
        )

    def _timing_tab(self):
        form = self._tab("Время")
        self._number(
            form,
            "fps",
            "Частота, кадр/с",
            decimals=2,
            special="Авто",
            hint="0 — исходная частота. Авто для видео — до 10 кадр/с.",
        )
        self._number(form, "start", "Начало, с", decimals=3)
        self._number(
            form, "duration", "Длительность, с", decimals=3, special="До конца"
        )
        self._number(
            form,
            "split",
            "Длина части, с",
            decimals=2,
            special="Один уровень",
            hint="Каждая часть станет отдельным уровнем.",
        )
        self._number(form, "max_frames", "Кадров на уровень")
        self._check(form, "loop", "Зациклить воспроизведение")

    def _scene_tab(self):
        form = self._tab("Сцена")
        self._number(form, "width", "Ширина, клеток", decimals=2)
        self._number(form, "height", "Высота, клеток", decimals=2)
        self._number(form, "bottom", "Отступ снизу, клеток", decimals=2)
        self._text(form, "background", "Цвет фона (HEX)")
        self._text(form, "title", "Название уровня", "Из имени файла")

    def retranslate(self, tr):
        for setter, message in self._texts:
            setter(tr(message))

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
