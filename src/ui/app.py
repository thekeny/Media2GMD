import sys

from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication

from config import ICON_PATH, QT_STYLE, STYLE_PATH

from .window import Window


def launch():
    app = QApplication.instance() or QApplication(sys.argv[:1])
    app.setWindowIcon(QIcon(str(ICON_PATH)))
    app.setStyle(QT_STYLE)
    app.setStyleSheet(STYLE_PATH.read_text(encoding="utf-8"))

    window = Window()
    window.show()
    return app.exec()
