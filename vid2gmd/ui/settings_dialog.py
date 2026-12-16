"""Controls for the converter's advanced settings."""

from PyQt6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from vid2gmd.converter.settings import SETTING_RANGES


def number_input(key, default, *, decimals=0, special="", hint=""):
    minimum, maximum = SETTING_RANGES[key]
    if decimals:
        field = QDoubleSpinBox()
        field.setDecimals(decimals)
    else:
        field = QSpinBox()
    field.setRange(minimum if default is not None else -1, maximum)
    field.setValue(default if default is not None else -1)
    field.setSpecialValueText(special)
    field.setToolTip(hint)
    return field


class SettingsDialog(QDialog):
    def __init__(self, defaults, parent):
        super().__init__(parent)
        self.setWindowTitle("Расширенные настройки")
        self.setModal(True)
        self.resize(490, 395)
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
        self._files_tab()

        actions = QHBoxLayout()
        actions.addStretch()
        done = QPushButton("Готово", objectName="primary")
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

    def _number(self, form, key, label, **options):
        field = number_input(key, getattr(self.defaults, key), **options)
        self.fields[key] = field
        form.addRow(label, field)

    def _check(self, form, key, label):
        field = QCheckBox(label)
        field.setChecked(getattr(self.defaults, key))
        self.fields[key] = field
        form.addRow(field)

    def _text(self, form, key, label, placeholder=""):
        field = QLineEdit(getattr(self.defaults, key))
        field.setPlaceholderText(placeholder)
        self.fields[key] = field
        form.addRow(label, field)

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

    def _files_tab(self):
        form = self._tab("Файлы")
        self._check(form, "preview", "Сохранить GIF результата")
        self._check(form, "save_report", "Сохранить отчёт JSON")
        self._check(form, "overwrite", "Заменять готовые файлы")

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
