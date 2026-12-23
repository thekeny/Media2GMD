from contextlib import closing
from pathlib import Path

from PyQt6.QtCore import QBuffer, QIODevice, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QImage, QMovie, QPixmap
from PyQt6.QtWidgets import QLabel, QPushButton, QVBoxLayout

from config import PREVIEW_HEIGHT, PREVIEW_WIDTH, SUPPORTED_EXTENSIONS
from src.converter.media import parts
from src.converter.settings import Settings


class MediaPicker(QPushButton):
    file_dropped = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent, objectName="mediaPicker")
        self._movie = None
        self._name = ""
        self.initUI()

    def initUI(self):
        self.setAcceptDrops(True)
        self.setAccessibleName("Select a media file")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setProperty("dragging", False)

        content = QVBoxLayout(self)
        content.setContentsMargins(20, 14, 20, 14)
        content.setSpacing(8)
        content.addStretch()

        self.image = QLabel(objectName="mediaImage")
        self.image.setFixedHeight(PREVIEW_HEIGHT)
        self.image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents
        )
        self.image.hide()
        content.addWidget(self.image)

        self.caption = QLabel(
            "Drop a file here\nor click to select one",
            objectName="mediaCaption",
        )
        self.caption.setTextFormat(Qt.TextFormat.PlainText)
        self.caption.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.caption.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents
        )
        content.addWidget(self.caption)
        content.addStretch()

    def _droppedFile(self, event):
        urls = event.mimeData().urls()
        if not self.isEnabled() or len(urls) != 1 or not urls[0].isLocalFile():
            return None

        path = Path(urls[0].toLocalFile())
        if path.suffix.lower() in SUPPORTED_EXTENSIONS and path.is_file():
            return path
        return None

    def _setDragging(self, active):
        if self.property("dragging") != active:
            self.setProperty("dragging", active)
            self.style().unpolish(self)
            self.style().polish(self)
            self.update()

    def dragEnterEvent(self, event):
        if self._droppedFile(event) is not None:
            self._setDragging(True)
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        if self.property("dragging"):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragLeaveEvent(self, event):
        self._setDragging(False)
        event.accept()

    def dropEvent(self, event):
        self._setDragging(False)
        path = self._droppedFile(event)
        if path is not None:
            event.acceptProposedAction()
            self.file_dropped.emit(str(path))
        else:
            event.ignore()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._updateCaption()

    def _updateCaption(self):
        if self._name:
            self.caption.setText(
                self.caption.fontMetrics().elidedText(
                    self._name,
                    Qt.TextElideMode.ElideMiddle,
                    self.contentsRect().width() - 40,
                )
            )

    def _showName(self, name):
        self._name = name
        self.setToolTip(name)
        self.setAccessibleDescription(name)
        self._updateCaption()

    def _clearPreview(self):
        self.image.clear()
        self.image.hide()

        if self._movie is not None:
            self._movie.stop()
            self._movie.deleteLater()
            self._movie = None

    def show_source(self, path):
        self._clearPreview()
        self._showName(path.name)

        try:
            with closing(
                parts(
                    path,
                    Settings(duration=0.01, resolution=256),
                    (0, 0, 0),
                    lambda: None,
                    lambda _: None,
                )
            ) as frames:
                rgb = next(frames)[0][0].rgb
        except (
            OSError,
            ValueError,
            RuntimeError,
            ImportError,
            StopIteration,
            OverflowError,
        ):
            return

        height, width, _ = rgb.shape
        image = QImage(
            rgb.tobytes(),
            width,
            height,
            width * 3,
            QImage.Format.Format_RGB888,
        )
        scaled = image.scaled(
            QSize(PREVIEW_WIDTH, PREVIEW_HEIGHT),
            Qt.AspectRatioMode.KeepAspectRatio,
        )
        pixmap = QPixmap.fromImage(scaled)
        self.image.setPixmap(pixmap)
        self.image.show()

    def show_result(self, path):
        data = QBuffer()
        try:
            data.setData(path.with_suffix(".gif").read_bytes())
        except OSError:
            return

        data.open(QIODevice.OpenModeFlag.ReadOnly)
        movie = QMovie(data, b"gif", self)
        data.setParent(movie)
        if not movie.jumpToFrame(0):
            movie.deleteLater()
            return

        self._clearPreview()
        self._showName(path.name)
        movie.setScaledSize(
            movie.currentPixmap().size().scaled(
                QSize(PREVIEW_WIDTH, PREVIEW_HEIGHT),
                Qt.AspectRatioMode.KeepAspectRatio,
            )
        )

        self._movie = movie
        self.image.setMovie(movie)
        self.image.show()
        movie.start()
