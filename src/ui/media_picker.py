"""Clickable drop target and media preview for the main window."""

from contextlib import closing
from pathlib import Path

from PyQt6.QtCore import QBuffer, QIODevice, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QImage, QMovie, QPixmap
from PyQt6.QtWidgets import QLabel, QPushButton, QVBoxLayout

from src.converter.media import SUPPORTED_EXTENSIONS, parts
from src.converter.settings import Settings

PREVIEW_SIZE = QSize(360, 124)
KEEP_ASPECT = Qt.AspectRatioMode.KeepAspectRatio


class MediaPicker(QPushButton):
    file_dropped = pyqtSignal(str)

    def __init__(self):
        super().__init__(objectName="mediaPicker")
        self.setAcceptDrops(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setProperty("dragging", False)
        self._movie = None
        self._name = ""

        content = QVBoxLayout(self)
        content.setContentsMargins(20, 14, 20, 14)
        content.setSpacing(8)
        content.addStretch()

        self.image = QLabel(objectName="mediaImage")
        self.image.setFixedHeight(PREVIEW_SIZE.height())
        self.image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents
        )
        self.image.hide()
        content.addWidget(self.image)

        self.caption = QLabel(objectName="mediaCaption")
        self.caption.setTextFormat(Qt.TextFormat.PlainText)
        self.caption.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.caption.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents
        )
        content.addWidget(self.caption)
        content.addStretch()

    def retranslate(self, tr):
        self.setAccessibleName(tr("Выбрать медиафайл"))
        if not self._name:
            self.caption.setText(
                tr("Перетащите файл сюда\nили нажмите, чтобы выбрать")
            )

    def _dropped_file(self, event):
        urls = event.mimeData().urls()
        if not self.isEnabled() or len(urls) != 1 or not urls[0].isLocalFile():
            return None
        path = Path(urls[0].toLocalFile())
        if path.suffix.lower() in SUPPORTED_EXTENSIONS and path.is_file():
            return path
        return None

    def _set_dragging(self, active):
        if self.property("dragging") != active:
            self.setProperty("dragging", active)
            self.style().unpolish(self)
            self.style().polish(self)
            self.update()

    def dragEnterEvent(self, event):
        if self._dropped_file(event) is not None:
            self._set_dragging(True)
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        if self.property("dragging"):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragLeaveEvent(self, event):
        self._set_dragging(False)
        event.accept()

    def dropEvent(self, event):
        self._set_dragging(False)
        path = self._dropped_file(event)
        if path is not None:
            event.acceptProposedAction()
            self.file_dropped.emit(str(path))
        else:
            event.ignore()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_caption()

    def _update_caption(self):
        if self._name:
            self.caption.setText(
                self.caption.fontMetrics().elidedText(
                    self._name,
                    Qt.TextElideMode.ElideMiddle,
                    self.contentsRect().width() - 40,
                )
            )

    def _show_name(self, name):
        self._name = name
        self.setToolTip(name)
        self.setAccessibleDescription(name)
        self._update_caption()

    def _clear_preview(self):
        self.image.clear()
        self.image.hide()
        if self._movie is not None:
            self._movie.stop()
            self._movie.deleteLater()
            self._movie = None

    def show_source(self, path):
        self._clear_preview()
        self._show_name(path.name)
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
        pixmap = QPixmap.fromImage(image.scaled(PREVIEW_SIZE, KEEP_ASPECT))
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
        self._clear_preview()
        self._show_name(path.name)
        movie.setScaledSize(
            movie.currentPixmap().size().scaled(PREVIEW_SIZE, KEEP_ASPECT)
        )
        self._movie = movie
        self.image.setMovie(movie)
        self.image.show()
        movie.start()
