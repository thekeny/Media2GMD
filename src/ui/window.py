import sys
from pathlib import Path

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices, QIcon
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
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

        defaults = Settings()
        self.advanced = SettingsDialog(defaults, self)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 22, 22, 22)
        layout.setSpacing(14)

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
        self.output.setAccessibleName(".gmd file")
        self.output.setPlaceholderText("Next to the source file")
        self.output.setEnabled(False)
        self.save_button = QPushButton("Browse…")
        self.save_button.setEnabled(False)
        self.save_button.clicked.connect(self.save_as)
        output_row = QHBoxLayout()
        output_row.setSpacing(8)
        output_row.addWidget(self.output, 1)
        output_row.addWidget(self.save_button)
        output_label = QLabel(".gmd file")
        output_label.setBuddy(self.output)
        form.addRow(output_label, output_row)

        self.file_options = QWidget()
        file_row = QHBoxLayout(self.file_options)
        file_row.setContentsMargins(0, 0, 0, 0)
        file_row.setSpacing(14)
        self.preview = QCheckBox("GIF")
        self.preview.setToolTip("Save GIF")
        self.save_report = QCheckBox("JSON report")
        self.overwrite = QCheckBox("Overwrite")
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
        objects_label = QLabel("Object limit")
        objects_label.setBuddy(self.objects)
        form.addRow(objects_label, self.objects)

        layout.addStretch()

        self.status = QLabel(objectName="status")
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        self.status.hide()
        layout.addWidget(self.status)

        self.progress = QProgressBar()
        self.progress.setAccessibleName("Conversion progress")
        self.progress.setTextVisible(False)
        self.progress.setRange(0, 0)
        self.progress.hide()
        layout.addWidget(self.progress)

        actions = QHBoxLayout()
        self.advanced_button = QPushButton("Advanced settings")
        self.advanced_button.clicked.connect(self.advanced.show)
        actions.addWidget(self.advanced_button)
        actions.addStretch()

        self.folder_button = QPushButton("Open folder")
        self.folder_button.clicked.connect(self.open_folder)
        self.folder_button.hide()
        actions.addWidget(self.folder_button)

        self.create_button = QPushButton("Create .gmd", objectName="primary")
        self.create_button.setEnabled(False)
        self.create_button.clicked.connect(self.run)
        actions.addWidget(self.create_button)
        layout.addLayout(actions)

    def browse(self):
        filters = ";;".join(
            (
                _file_filter(
                    "All supported formats", SUPPORTED_EXTENSIONS
                ),
                _file_filter("Images and animations", IMAGE_EXTENSIONS),
                _file_filter("Videos", VIDEO_EXTENSIONS),
            )
        )
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select a media file",
            str(self.source.parent) if self.source is not None else "",
            filters,
            options=QFileDialog.Option.DontUseNativeDialog,
        )
        if path:
            self.select(path)

    def select(self, filename):
        path = Path(filename)
        if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            QMessageBox.warning(self, APP_NAME, "Unsupported file format.")
            return
        if not path.is_file():
            QMessageBox.warning(self, APP_NAME, "File not found.")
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
        options = QFileDialog.Option.DontUseNativeDialog
        if not self.overwrite.isChecked():
            options |= QFileDialog.Option.DontConfirmOverwrite
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save level",
            self.output.text() or str(self.default_output()),
            "GDShare (*.gmd)",
            options=options,
        )
        if path:
            self.output.setText(str(Path(path).with_suffix(".gmd")))

    def open_folder(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.folder)))

    def show_status(self, message):
        self.status.setText(message)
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
            settings.validate()
        except ValueError as exc:
            QMessageBox.warning(self, APP_NAME, str(exc))
            return

        output = self.output.text().strip() or self.default_output()
        self.job = Job(self.source, output, settings)
        self.job.progress.connect(self.update_progress)
        self.job.failed.connect(self.conversion_failed)
        self.job.succeeded.connect(self.conversion_done)
        self.job.cancelled.connect(self.conversion_cancelled)
        self.job.finished.connect(self.conversion_finished)
        self.folder_button.hide()
        self.show_status("Reading file…")
        self.progress.show()
        self.create_button.setText("Stop")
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
        ):
            control.setDisabled(busy)

    def stop(self):
        self.job.cancel()
        self.create_button.setEnabled(False)
        self.show_status("Stopping…")

    def conversion_done(self, reports):
        path = Path(reports[0]["file"])
        self.folder = path.parent
        self.folder_button.show()
        if len(reports) == 1:
            self.show_status("Level saved")
        else:
            self.show_status(f".gmd files created: {len(reports)}")
        if reports[0]["settings"]["preview"]:
            self.media.show_result(path)
        else:
            self.media.show_source(self.source)

    def conversion_failed(self, message):
        self.show_status("Could not create .gmd")
        if not self._closing:
            QMessageBox.warning(self, APP_NAME, message)

    def conversion_cancelled(self):
        self.show_status("Stopped. Completed files were kept.")

    def conversion_finished(self):
        self.job.deleteLater()
        self.job = None
        if self._closing:
            self.close()
            return
        self.progress.hide()
        self.set_busy(False)
        self.create_button.setText("Create .gmd")
        self.create_button.setEnabled(True)

    def closeEvent(self, event):
        if self.job is None:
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
