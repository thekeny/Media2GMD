from pathlib import Path

from PyQt6 import uic
from PyQt6.QtCore import QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import QFileDialog, QMessageBox, QWidget

from src import APP_NAME
from src.converter.media import IMAGE_EXTENSIONS, SUPPORTED_EXTENSIONS
from src.converter.media import VIDEO_EXTENSIONS
from src.converter.settings import Settings

from . import UI_RESOURCES
from .settings_dialog import SettingsDialog, setNumber
from .worker import Job


def fileFilter(label, extensions):
    patterns = " ".join(f"*{ext}" for ext in extensions)
    return f"{label} ({patterns})"


class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.source = None
        self.folder = None
        self.job = None
        self._closing = False
        self.initUI()

    def initUI(self):
        uic.loadUi(str(UI_RESOURCES / "window.ui"), self)
        self.setWindowTitle(APP_NAME)

        defaults = Settings()
        self.advanced = SettingsDialog(defaults, self)
        self.preview.setChecked(defaults.preview)
        self.saveReport.setChecked(defaults.save_report)
        self.overwrite.setChecked(defaults.overwrite)
        setNumber(self.objects, "objects", defaults.objects)

        self.status.hide()
        self.progress.hide()
        self.folderButton.hide()

        self.mediaPicker.clicked.connect(self.browse)
        self.mediaPicker.file_dropped.connect(self.select)
        self.saveButton.clicked.connect(self.saveAs)
        self.advancedButton.clicked.connect(self.advanced.show)
        self.folderButton.clicked.connect(self.openFolder)
        self.primary.clicked.connect(self.run)

    def browse(self):
        filters = ";;".join(
            (
                fileFilter(
                    "All supported formats", SUPPORTED_EXTENSIONS
                ),
                fileFilter("Images and animations", IMAGE_EXTENSIONS),
                fileFilter("Videos", VIDEO_EXTENSIONS),
            )
        )

        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select a media file",
            str(self.source.parent) if self.source is not None else "",
            filters,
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
        self.output.setText(str(self.defaultOutput()))
        self.output.setEnabled(True)
        self.saveButton.setEnabled(True)
        self.primary.setEnabled(True)
        self.status.hide()
        self.folderButton.hide()
        self.mediaPicker.show_source(path)

    def defaultOutput(self):
        return self.source.with_name(self.source.stem + "_GD.gmd")

    def saveAs(self):
        options = QFileDialog.Option(0)
        if not self.overwrite.isChecked():
            options |= QFileDialog.Option.DontConfirmOverwrite

        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save level",
            self.output.text() or str(self.defaultOutput()),
            "GDShare (*.gmd)",
            options=options,
        )
        if path:
            self.output.setText(str(Path(path).with_suffix(".gmd")))

    def openFolder(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.folder)))

    def showStatus(self, message):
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
            save_report=self.saveReport.isChecked(),
            overwrite=self.overwrite.isChecked(),
            **self.advanced.values(),
        )

        try:
            settings.validate()
        except ValueError as exc:
            QMessageBox.warning(self, APP_NAME, str(exc))
            return

        output = self.output.text().strip() or self.defaultOutput()
        self.job = Job(self.source, output, settings)
        self.job.progress.connect(self.updateProgress)
        self.job.failed.connect(self.conversionFailed)
        self.job.succeeded.connect(self.conversionDone)
        self.job.cancelled.connect(self.conversionCancelled)
        self.job.finished.connect(self.conversionFinished)

        self.folderButton.hide()
        self.showStatus("Reading file…")
        self.progress.show()
        self.primary.setText("Stop")
        self.setBusy(True)

        self.job.start()

    def updateProgress(self, message):
        if self.primary.isEnabled():
            self.status.setText(message)

    def setBusy(self, busy):
        for control in (
            self.mediaPicker,
            self.output,
            self.saveButton,
            self.fileOptions,
            self.objects,
            self.advancedButton,
        ):
            control.setDisabled(busy)

    def stop(self):
        self.job.cancel()
        self.primary.setEnabled(False)
        self.showStatus("Stopping…")

    def conversionDone(self, reports):
        path = Path(reports[0]["file"])
        self.folder = path.parent
        self.folderButton.show()

        if len(reports) == 1:
            self.showStatus("Level saved")
        else:
            self.showStatus(f".gmd files created: {len(reports)}")

        if reports[0]["settings"]["preview"]:
            self.mediaPicker.show_result(path)
        else:
            self.mediaPicker.show_source(self.source)

    def conversionFailed(self, message):
        self.showStatus("Could not create .gmd")
        if not self._closing:
            QMessageBox.warning(self, APP_NAME, message)

    def conversionCancelled(self):
        self.showStatus("Stopped. Completed files were kept.")

    def conversionFinished(self):
        self.job.deleteLater()
        self.job = None

        if self._closing:
            self.close()
            return

        self.progress.hide()
        self.setBusy(False)
        self.primary.setText("Create .gmd")
        self.primary.setEnabled(True)

    def closeEvent(self, event):
        if self.job is None:
            event.accept()
        else:
            self._closing = True
            self.stop()
            event.ignore()
