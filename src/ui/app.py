import sys
from pathlib import Path

from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication

from . import UI_RESOURCES
from .window import Window

UI_DIR = Path(__file__).resolve().parent
STYLE_PATH = UI_RESOURCES / "style.css"
ICON_PATH = UI_DIR.parents[1] / "images" / "icon.svg"


def launch():
    app = QApplication.instance() or QApplication(sys.argv[:1])
    app.setWindowIcon(QIcon(str(ICON_PATH)))
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE_PATH.read_text(encoding="utf-8"))

    window = Window()
    window.show()
    return app.exec()
