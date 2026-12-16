import sys
from functools import partial
from pathlib import Path

from PyQt6.QtCore import QLibraryInfo, QSettings, Qt, QTranslator, QUrl
from PyQt6.QtGui import QDesktopServices, QIcon
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from src import APP_NAME
from src.converter.media import (
    IMAGE_EXTENSIONS,
    SUPPORTED_EXTENSIONS,
    VIDEO_EXTENSIONS,
)
from src.converter.settings import Settings
from src.i18n import LANGUAGES, translate

from .media_picker import MediaPicker
from .settings_dialog import SettingsDialog, number_input
from .worker import Job

STYLE = Path(__file__).with_name("style.qss").read_text(encoding="utf-8")
ICON_PATH = Path(__file__).resolve().parents[2] / "icon.svg"


def _file_filter(label, extensions):
    patterns = " ".join(f"*{ext}" for ext in extensions)
    return f"{label} ({patterns})"


class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.resize(600, 390)
        self.setMinimumWidth(510)
        self.source = None
        self.folder = None
        self.job = None
        self._closing = False
        self._status_message = None
        self.preferences = QSettings(
            QSettings.defaultFormat(), QSettings.Scope.UserScope,
            APP_NAME, APP_NAME,
        )
        self.qt_translator = QTranslator(self)

        defaults = Settings()
        self.advanced = SettingsDialog(defaults, self)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 12, 22, 22)
        layout.setSpacing(14)

        self.language = QComboBox()
        for code in LANGUAGES:
            self.language.addItem(code.upper(), code)
        saved = self.preferences.value("language", "ru", type=str)
        self.language.setCurrentIndex(max(0, self.language.findData(saved)))
        layout.addWidget(self.language, alignment=Qt.AlignmentFlag.AlignRight)

        self.media = MediaPicker()
        self.media.clicked.connect(self.browse)
        self.media.file_dropped.connect(self.select)
        layout.addWidget(self.media)

        form = QFormLayout()
        form.setHorizontalSpacing(18)
        form.setVerticalSpacing(9)
        form.setFieldGrowthPolicy(
            QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow
        )
        layout.addLayout(form)

        self.output = QLineEdit()
        self.output.setEnabled(False)
        self.save_button = QPushButton()
        self.save_button.setEnabled(False)
        self.save_button.clicked.connect(self.save_as)
        output_row = QHBoxLayout()
        output_row.setSpacing(8)
        output_row.addWidget(self.output, 1)
        output_row.addWidget(self.save_button)
        self.output_label = QLabel()
        self.output_label.setBuddy(self.output)
        form.addRow(self.output_label, output_row)

        self.file_options = QWidget()
        file_row = QHBoxLayout(self.file_options)
        file_row.setContentsMargins(0, 0, 0, 0)
        file_row.setSpacing(14)
        self.preview = QCheckBox("GIF")
        self.save_report = QCheckBox()
        self.overwrite = QCheckBox()
        for checkbox, checked in (
            (self.preview, defaults.preview),
            (self.save_report, defaults.save_report),
            (self.overwrite, defaults.overwrite),
        ):
            checkbox.setChecked(checked)
            file_row.addWidget(checkbox)
        file_row.addStretch()
        form.addRow(self.file_options)

        self.objects = number_input("objects", defaults.objects)
        self.objects.setMaximumWidth(145)
        self.objects_label = QLabel()
        self.objects_label.setBuddy(self.objects)
        form.addRow(self.objects_label, self.objects)

        layout.addStretch()

        self.status = QLabel(objectName="status")
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        self.status.hide()
        layout.addWidget(self.status)

        self.progress = QProgressBar()
        self.progress.setTextVisible(False)
        self.progress.setRange(0, 0)
        self.progress.hide()
        layout.addWidget(self.progress)

        actions = QHBoxLayout()
        self.advanced_button = QPushButton()
        self.advanced_button.clicked.connect(self.advanced.show)
        actions.addWidget(self.advanced_button)
        actions.addStretch()

        self.folder_button = QPushButton()
        self.folder_button.clicked.connect(self.open_folder)
        self.folder_button.hide()
        actions.addWidget(self.folder_button)

        self.create_button = QPushButton(objectName="primary")
        self.create_button.setEnabled(False)
        self.create_button.clicked.connect(self.run)
        actions.addWidget(self.create_button)
        layout.addLayout(actions)
        self.retranslate()
        self.language.currentIndexChanged.connect(self.change_language)

    def change_language(self):
        self.preferences.setValue("language", self.language.currentData())
        self.preferences.sync()
        self.retranslate()

    def retranslate(self):
        language = self.language.currentData()
        self.translate = partial(translate, language=language)
        tr = self.translate

        app = QApplication.instance()
        app.removeTranslator(self.qt_translator)
        translations = QLibraryInfo.path(
            QLibraryInfo.LibraryPath.TranslationsPath
        )
        if language != "en" and self.qt_translator.load(
            f"qtbase_{language}", translations
        ):
            app.installTranslator(self.qt_translator)

        self.language.setAccessibleName(tr("Язык"))
        self.language.setToolTip(tr("Язык"))
        self.output_label.setText(tr("Файл .gmd"))
        self.output.setAccessibleName(tr("Файл .gmd"))
        self.output.setPlaceholderText(tr("Рядом с исходным файлом"))
        self.save_button.setText(tr("Обзор…"))
        self.preview.setToolTip(tr("Сохранить GIF"))
        self.save_report.setText(tr("Отчёт JSON"))
        self.overwrite.setText(tr("Заменять файлы"))
        self.objects_label.setText(tr("Лимит объектов"))
        self.progress.setAccessibleName(tr("Ход конвертации"))
        self.advanced_button.setText(tr("Расширенные настройки"))
        self.folder_button.setText(tr("Открыть папку"))
        self.create_button.setText(tr("Создать .gmd"))
        self.media.retranslate(tr)
        self.advanced.retranslate(tr)
        if not self.status.isHidden() and self._status_message is not None:
            message, values = self._status_message
            self.status.setText(tr(message, **values))

    def browse(self):
        tr = self.translate
        filters = ";;".join(
            (
                _file_filter(
                    tr("Все поддерживаемые форматы"), SUPPORTED_EXTENSIONS
                ),
                _file_filter(tr("Изображения и анимации"), IMAGE_EXTENSIONS),
                _file_filter(tr("Видео"), VIDEO_EXTENSIONS),
            )
        )
        path, _ = QFileDialog.getOpenFileName(
            self,
            tr("Выбрать медиафайл"),
            str(self.source.parent) if self.source is not None else "",
            filters,
        )
        if path:
            self.select(path)

    def select(self, filename):
        path = Path(filename)
        if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            QMessageBox.warning(
                self, APP_NAME,
                self.translate("Формат файла не поддерживается."),
            )
            return
        if not path.is_file():
            QMessageBox.warning(
                self, APP_NAME, self.translate("Файл не найден.")
            )
            return

        self.source = path
        self.output.setText(str(self.default_output()))
        self.output.setEnabled(True)
        self.save_button.setEnabled(True)
        self.create_button.setEnabled(True)
        self.status.hide()
        self.folder_button.hide()
        self.media.show_source(path)

    def default_output(self):
        return self.source.with_name(self.source.stem + "_GD.gmd")

    def save_as(self):
        options = QFileDialog.Option(0)
        if not self.overwrite.isChecked():
            options |= QFileDialog.Option.DontConfirmOverwrite
        path, _ = QFileDialog.getSaveFileName(
            self,
            self.translate("Сохранить уровень"),
            self.output.text() or str(self.default_output()),
            "GDShare (*.gmd)",
            options=options,
        )
        if path:
            self.output.setText(str(Path(path).with_suffix(".gmd")))

    def open_folder(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.folder)))

    def show_status(self, message, **values):
        self._status_message = (message, values)
        self.status.setText(self.translate(message, **values))
        self.status.show()

    def run(self):
        if self.job is not None:
            self.stop()
            return
        if self.source is None:
            return
        settings = Settings(
            objects=self.objects.value(),
            preview=self.preview.isChecked(),
            save_report=self.save_report.isChecked(),
            overwrite=self.overwrite.isChecked(),
            **self.advanced.values(),
        )
        try:
            settings.validate(tr=self.translate)
        except ValueError as exc:
            QMessageBox.warning(self, APP_NAME, str(exc))
            return

        output = self.output.text().strip() or self.default_output()
        self.job = Job(self.source, output, settings, tr=self.translate)
        self.job.progress.connect(self.update_progress)
        self.job.failed.connect(self.conversion_failed)
        self.job.succeeded.connect(self.conversion_done)
        self.job.cancelled.connect(self.conversion_cancelled)
        self.job.finished.connect(self.conversion_finished)
        self.folder_button.hide()
        self.show_status("Чтение файла…")
        self.progress.show()
        self.create_button.setText(self.translate("Остановить"))
        self.set_busy(True)
        self.job.start()

    def update_progress(self, message):
        if self.create_button.isEnabled():
            self.status.setText(message)

    def set_busy(self, busy):
        for control in (
            self.media,
            self.output,
            self.save_button,
            self.file_options,
            self.objects,
            self.advanced_button,
            self.language,
        ):
            control.setDisabled(busy)

    def stop(self):
        self.job.cancel()
        self.create_button.setEnabled(False)
        self.show_status("Остановка…")

    def conversion_done(self, reports):
        path = Path(reports[0]["file"])
        self.folder = path.parent
        self.folder_button.show()
        if len(reports) == 1:
            self.show_status("Уровень сохранён")
        else:
            self.show_status(
                "Создано файлов .gmd: {count}", count=len(reports)
            )
        if reports[0]["settings"]["preview"]:
            self.media.show_result(path)
        else:
            self.media.show_source(self.source)

    def conversion_failed(self, message):
        self.show_status("Не удалось создать .gmd")
        if not self._closing:
            QMessageBox.warning(self, APP_NAME, message)

    def conversion_cancelled(self):
        self.show_status("Остановлено. Записанные файлы сохранены.")

    def conversion_finished(self):
        self.job.deleteLater()
        self.job = None
        if self._closing:
            self.close()
            return
        self.progress.hide()
        self.set_busy(False)
        self.create_button.setText(self.translate("Создать .gmd"))
        self.create_button.setEnabled(True)

    def closeEvent(self, event):
        if self.job is None:
            QApplication.instance().removeTranslator(self.qt_translator)
            event.accept()
        else:
            self._closing = True
            self.stop()
            event.ignore()


def launch():
    app = QApplication.instance() or QApplication(sys.argv[:1])
    app.setWindowIcon(QIcon(str(ICON_PATH)))
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    window = Window()
    window.show()
    return app.exec()
