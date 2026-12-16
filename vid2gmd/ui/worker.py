"""Keep conversion off the Qt main thread."""

import threading

from PyQt6.QtCore import QThread, pyqtSignal

from vid2gmd.converter.core import convert


class Job(QThread):
    message = pyqtSignal(str)
    success = pyqtSignal(list)
    failed = pyqtSignal(str)

    def __init__(self, args):
        super().__init__()
        self.args = args
        self.stop = threading.Event()

    def run(self):
        def check():
            if self.stop.is_set():
                raise InterruptedError(
                    "Остановлено. Уже записанные части сохранены."
                )

        try:
            self.success.emit(
                convert(*self.args, progress=self.message.emit, cancel=check)
            )
        except Exception as exc:
            self.failed.emit(str(exc) or type(exc).__name__)
