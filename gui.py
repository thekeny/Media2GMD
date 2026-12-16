"""Russian desktop frontend. No browser, server, or external upload."""

import sys
import threading
from pathlib import Path

from PyQt6.QtCore import QBuffer, QIODevice, Qt, QThread, QUrl, pyqtSignal
from PyQt6.QtGui import QDesktopServices, QImage, QMovie, QPixmap
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from media import IMAGE_EXTENSIONS, SUPPORTED_EXTENSIONS, VIDEO_EXTENSIONS, parts
from media2gmd import APP_NAME, Settings, convert


def file_filter(label, extensions):
    patterns = " ".join(f"*{ext}" for ext in extensions)
    return f"{label} ({patterns})"


SOURCE_FILTER = ";;".join(
    [
        file_filter("Все поддерживаемые форматы", SUPPORTED_EXTENSIONS),
        file_filter("Изображения и анимации", IMAGE_EXTENSIONS),
        file_filter("Видео", VIDEO_EXTENSIONS),
        "Все файлы (*)",
    ]
)

STYLE = """
QWidget{background:#10141d;color:#eef3fa;font:10pt 'Segoe UI';}
QLabel{background:transparent;}
QLabel#logo{font:700 21pt 'Segoe UI';color:#62e1ca;}
QLabel#muted{color:#a7b3c9;}
QLabel#panel{background:#090c12;color:#afbdd3;border:1px solid #2c3748;border-radius:10px;}
QLabel#result{color:#70e1ce;font-weight:600;}
QPushButton,QLineEdit,QSpinBox,QDoubleSpinBox{background:#1b2230;border:1px solid #354057;border-radius:6px;min-height:26px;padding:3px 9px;}
QPushButton{background:#252f42;font-weight:600;min-height:28px;}
QPushButton:hover{background:#344359;}
QPushButton#primary{background:#5cdcc3;color:#0c2222;border:none;padding:7px 22px;font:700 11pt 'Segoe UI';}
QPushButton#primary:hover{background:#7bebd5;}
QPushButton:disabled,QPushButton#primary:disabled{background:#1c2330;color:#77869d;}
QLineEdit:focus,QSpinBox:focus,QDoubleSpinBox:focus{border:1px solid #5cdcc3;}
QTabWidget::pane{border:1px solid #30394b;border-radius:7px;}
QTabBar::tab{padding:9px 13px;color:#a7b3c9;border-bottom:2px solid transparent;}
QTabBar::tab:selected{color:#62e1ca;border-color:#62e1ca;}
QProgressBar{border:0px;background:#283044;border-radius:2px;max-height:4px;}
QProgressBar::chunk{background:#62e1ca;border-radius:2px;}
QCheckBox{spacing:8px;}
QSpinBox::up-button,QDoubleSpinBox::up-button,QSpinBox::down-button,QDoubleSpinBox::down-button{background:#465874;border:1px solid #293549;width:18px;border-radius:3px;}
QSpinBox::up-button:hover,QDoubleSpinBox::up-button:hover,QSpinBox::down-button:hover,QDoubleSpinBox::down-button:hover{background:#6282a9;}
QToolTip{background:#242d3d;color:#f1f5fa;border:1px solid #53688a;}
"""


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
                raise InterruptedError("Остановлено. Уже записанные части сохранены.")

        try:
            self.success.emit(
                convert(*self.args, progress=self.message.emit, cancel=check)
            )
        except Exception as e:  # noqa: BLE001 - return worker errors to the GUI thread
            self.failed.emit(str(e) or type(e).__name__)


class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.resize(930, 715)
        self.setAcceptDrops(True)
        self.job = None
        self.movie = None
        self.folder = None
        self.widgets = {}
        self.cfg = Settings()
        root = QVBoxLayout(self)
        root.setContentsMargins(25, 19, 25, 20)
        root.setSpacing(12)
        top = QHBoxLayout()
        top.addWidget(QLabel(APP_NAME, objectName="logo"))
        top.addWidget(
            QLabel(
                "  Изображения, анимации и видео для Geometry Dash 2.2",
                objectName="muted",
            )
        )
        top.addStretch()
        root.addLayout(top)
        self.src = QLineEdit()
        self.dst = QLineEdit()
        self.src.setPlaceholderText(
            "Выберите или перетащите изображение, GIF, WebP, APNG или видео"
        )
        self.dst.setPlaceholderText("Имя выходного файла .gmd")
        self.src.editingFinished.connect(self.from_field)
        self.src.textEdited.connect(lambda _: self.dst.clear())
        self.paths = QWidget()
        rows = QVBoxLayout(self.paths)
        rows.setContentsMargins(0, 0, 0, 0)
        for label, field, action in [
            ("Открыть…", self.src, self.browse),
            ("Сохранить…", self.dst, self.save_as),
        ]:
            row = QHBoxLayout()
            row.addWidget(field)
            btn = QPushButton(label)
            btn.setFixedWidth(129)
            btn.clicked.connect(action)
            row.addWidget(btn)
            rows.addLayout(row)
        root.addWidget(self.paths)
        mid = QHBoxLayout()
        mid.setSpacing(22)
        root.addLayout(mid, 1)
        self.tabs = QTabWidget()
        mid.addWidget(self.tabs, 11)
        self.tab("Объекты")
        self.number(
            "objects",
            "Всего на уровень",
            60,
            500000,
            "Прямоугольники изображения и триггеры",
        )
        self.number(
            "per_frame",
            "Максимум на кадр",
            1,
            65536,
            "Только прямоугольники изображения",
        )
        self.number(
            "min_detail",
            "Резерв на кадр",
            1,
            65536,
            "Больший резерв даёт меньше кадров и больше деталей. Это ориентир для подбора числа кадров.",
        )
        self.number(
            "resolution",
            "Сетка по длинной стороне",
            16,
            256,
            "Больше ячеек — точнее контуры, дольше обработка",
        )
        self.number("colors", "Цветов в палитре", 2, 256)
        self.number(
            "tolerance",
            "Упрощение",
            0,
            255,
            "Чем выше порог, тем больше близких оттенков объединяется",
            1,
        )
        self.tab("Время")
        self.number(
            "fps",
            "Частота, кадр/с",
            -1,
            60,
            "0 сохраняет исходные кадры. Авто для видео — до 10 кадров/с.",
            2,
            "Авто",
        )
        self.number("start", "Начало, с", 0, 86400, "С какой секунды начать", 3)
        self.number(
            "duration",
            "Длительность, с",
            0,
            86400,
            "0 — до конца исходника",
            3,
            "До конца",
        )
        self.number(
            "split",
            "Длина части, с",
            0,
            86400,
            "Каждая часть станет отдельным уровнем",
            2,
            "Один уровень",
        )
        self.number("max_frames", "Кадров на уровень", 1, 500)
        self.check("loop", "Зациклить воспроизведение")
        self.tab("Сцена")
        self.number(
            "width", "Ширина, клеток", 0.5, 16, "Картинка вписывается без растяжения", 2
        )
        self.number(
            "height", "Высота, клеток", 0.5, 9, "Картинка вписывается без растяжения", 2
        )
        self.number(
            "bottom",
            "Отступ снизу, клеток",
            0,
            8,
            "Расстояние от нулевой линии до нижнего края изображения",
            2,
        )
        self.widgets["background"] = QLineEdit("#000000")
        self.form.addRow("Фон HEX", self.widgets["background"])
        self.widgets["title"] = QLineEdit()
        self.widgets["title"].setPlaceholderText("Из имени файла")
        self.form.addRow("Название в GD", self.widgets["title"])
        right = QVBoxLayout()
        mid.addLayout(right, 10)
        self.caption = QLabel("ПРЕДПРОСМОТР", objectName="muted")
        right.addWidget(self.caption)
        self.picture = QLabel(
            "Перетащите файл в окно\n\nPNG, JPG, BMP, GIF, WebP, APNG\nMP4, MOV, WebM и другие видео",
            objectName="panel",
        )
        self.picture.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.picture.setMinimumSize(310, 172)
        self.picture.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored
        )
        right.addWidget(self.picture, 1)
        self.info = QLabel(
            "Рядом с уровнем появится отчёт JSON.\nЗвук в уровень не переносится.",
            objectName="muted",
        )
        self.info.setWordWrap(True)
        self.info.setMinimumHeight(44)
        right.addWidget(self.info)
        self.check("preview", "Сохранить GIF результата", right)
        self.check("overwrite", "Заменять готовые файлы", right)
        self.bar = QProgressBar()
        self.bar.setTextVisible(False)
        self.bar.setValue(0)
        root.addWidget(self.bar)
        action = QHBoxLayout()
        self.status = QLabel("Выберите исходник", objectName="muted")
        self.status.setWordWrap(True)
        action.addWidget(self.status, 1)
        self.open_btn = QPushButton("Папка результата")
        self.open_btn.setEnabled(False)
        self.open_btn.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.folder)))
        )
        action.addWidget(self.open_btn)
        self.run_btn = QPushButton("Создать .gmd", objectName="primary")
        self.run_btn.clicked.connect(self.run)
        action.addWidget(self.run_btn)
        root.addLayout(action)

    def tab(self, title):
        panel = QWidget()
        self.form = QFormLayout(panel)
        self.form.setContentsMargins(16, 16, 16, 12)
        self.form.setVerticalSpacing(10)
        self.form.setFieldGrowthPolicy(
            QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow
        )
        self.tabs.addTab(panel, title)

    def number(self, key, label, lo, hi, hint="", decimals=0, special=""):
        w = QDoubleSpinBox() if decimals else QSpinBox()
        if decimals:
            w.setDecimals(decimals)
        w.setRange(lo, hi)
        w.setMinimumWidth(120)
        if special:
            w.setSpecialValueText(special)
        default = getattr(self.cfg, key)
        w.setValue(default if default is not None else -1)
        w.setToolTip(hint)
        self.form.addRow(label, w)
        self.widgets[key] = w

    def check(self, key, text, layout=None):
        w = QCheckBox(text)
        w.setChecked(getattr(self.cfg, key))
        self.widgets[key] = w
        if layout is None:
            self.form.addRow(w)
        else:
            layout.addWidget(w)

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls() and not self.job:
            e.acceptProposedAction()

    def dropEvent(self, e):
        if not self.job:
            self.select(e.mimeData().urls()[0].toLocalFile())

    def browse(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Открыть изображение, анимацию или видео",
            "",
            SOURCE_FILTER,
        )
        if path:
            self.select(path)

    def from_field(self):
        if self.src.text() and not self.dst.text():
            self.select(self.src.text().strip('"'))

    def select(self, name):
        p = Path(name)
        if not p.is_file():
            return
        self.src.setText(str(p))
        self.dst.setText(str(p.with_name(p.stem + "_GD.gmd")))
        self.status.setText("Готово к конвертации")
        self.caption.setText("ИСХОДНИК")
        self.open_btn.setEnabled(False)
        self.bar.setValue(0)
        self.picture.clear()
        if self.movie:
            self.movie.stop()
            self.movie = None
        try:
            from PIL import Image

            gen = parts(
                p,
                Settings(duration=0.01, resolution=256),
                (0, 0, 0),
                lambda: None,
                lambda s: None,
            )
            try:
                a = next(gen)[0][0].rgb
            finally:
                gen.close()
            from PIL import ImageOps

            scaled = ImageOps.contain(
                Image.fromarray(a),
                (
                    min(246, self.picture.width() - 4),
                    min(246, self.picture.height() - 4),
                ),
                Image.Resampling.LANCZOS,
            )
            pixels = scaled.convert("RGB").tobytes()
            qimage = QImage(
                pixels,
                scaled.width,
                scaled.height,
                scaled.width * 3,
                QImage.Format.Format_RGB888,
            ).copy()
            self.picture.setPixmap(QPixmap.fromImage(qimage))
            self.info.setText(
                f"{p.name[:42]}  ·  {p.stat().st_size / 1048576:.2f} МБ\nПропорции кадра сохранятся."
            )
        except (
            OSError,
            ValueError,
            RuntimeError,
            ImportError,
            StopIteration,
            OverflowError,
        ):
            self.picture.setText("Предпросмотр недоступен")

    def save_as(self):
        p, _ = QFileDialog.getSaveFileName(
            self, "Результат", self.dst.text(), "GDShare (*.gmd)"
        )
        if p:
            self.dst.setText(p)

    def config(self):
        opts = {}
        for k, w in self.widgets.items():
            opts[k] = (
                w.isChecked()
                if isinstance(w, QCheckBox)
                else w.text()
                if isinstance(w, QLineEdit)
                else w.value()
            )
        if opts["fps"] < 0:
            opts["fps"] = None
        return Settings(**opts)

    def run(self):
        if self.job:
            self.job.stop.set()
            self.status.setText("Остановка…")
            return
        if not self.src.text() or not self.dst.text():
            self.browse() if not self.src.text() else self.save_as()
            return
        if self.movie:
            self.movie.stop()
            self.picture.clear()
            self.movie = None
        config = self.config()
        if config.height + config.bottom > 9:
            self.tabs.setCurrentIndex(2)
        self.job = Job((self.src.text(), self.dst.text(), config))
        self.job.message.connect(self.status.setText)
        self.job.failed.connect(self.failed)
        self.job.success.connect(self.done)
        self.job.finished.connect(self.ready)
        self.run_btn.setText("Остановить")
        self.open_btn.setEnabled(False)
        self.bar.setRange(0, 0)
        self.lock(True)
        self.job.start()

    def lock(self, value):
        for w in (
            self.tabs,
            self.paths,
            self.widgets["overwrite"],
            self.widgets["preview"],
        ):
            w.setDisabled(value)

    def ready(self):
        self.lock(False)
        self.run_btn.setText("Создать .gmd")
        self.job.deleteLater()
        self.job = None

    def failed(self, msg):
        self.status.setText("Прервано")
        self.bar.setRange(0, 100)
        self.bar.setValue(0)
        QMessageBox.warning(self, APP_NAME, msg)

    def done(self, reports):
        self.bar.setRange(0, 100)
        self.bar.setValue(100)
        r = reports[0]
        self.folder = Path(r["file"]).parent
        self.open_btn.setEnabled(True)
        self.status.setText(
            f"Готово  ·  файлов GMD — {len(reports)}  ·  {sum(i['duration_s'] for i in reports):.3f} с"
        )
        self.info.setText(
            f"{Path(r['file']).name[:35]}\n{r['objects']:,} объектов  ·  {r['frames']} из {r['samples']} кадров  ·  {r['bytes'] / 1024:.1f} КБ".replace(
                ",", " "
            )
        )
        if r["settings"]["preview"]:
            self.caption.setText(
                "РЕЗУЛЬТАТ  /  ЧАСТЬ 1" if len(reports) > 1 else "РЕЗУЛЬТАТ"
            )
            self.movie_buffer = QBuffer()
            self.movie_buffer.setData(Path(r["file"]).with_suffix(".gif").read_bytes())
            self.movie_buffer.open(QIODevice.OpenModeFlag.ReadOnly)
            self.movie = QMovie(self.movie_buffer, b"gif")
            self.movie.jumpToFrame(0)
            self.movie.setScaledSize(
                self.movie.currentPixmap()
                .size()
                .scaled(232, 232, Qt.AspectRatioMode.KeepAspectRatio)
            )
            self.picture.setMovie(self.movie)
            self.movie.start()
        else:
            self.caption.setText("РЕЗУЛЬТАТ")
            self.picture.setText("Уровень сохранён")

    def closeEvent(self, event):
        if self.job:
            self.job.stop.set()
            event.ignore()
            self.status.setText("Останавливаю конвертацию…")
        else:
            event.accept()


def launch():
    app = QApplication.instance() or QApplication(sys.argv[:1])
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    win = Window()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    launch()
