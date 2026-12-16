"""Keep conversion off the Qt main thread."""

import threading

from PyQt6.QtCore import QThread, pyqtSignal

from vid2gmd.converter.core import convert


class Job(QThread):
    progress = pyqtSignal(str)
    succeeded = pyqtSignal(list)
    failed = pyqtSignal(str)
    cancelled = pyqtSignal()

    def __init__(self, source, output, settings):
        super().__init__()
        self.source = source
        self.output = output
        self.settings = settings
        self._stop = threading.Event()

    def cancel(self):
        self._stop.set()

    def _check_cancelled(self):
        if self._stop.is_set():
            raise InterruptedError

    def run(self):
        try:
            reports = convert(
                self.source,
                self.output,
                self.settings,
                progress=self.progress.emit,
                cancel=self._check_cancelled,
            )
        except InterruptedError:
            self.cancelled.emit()
        except Exception as exc:
            self.failed.emit(str(exc) or type(exc).__name__)
        else:
            self.succeeded.emit(reports)
