"""Command-line argument parsing and conversion."""

import argparse
from pathlib import Path

from src import APP_NAME
from src.converter.core import convert
from src.converter.settings import Settings


def cli():
    p = argparse.ArgumentParser(
        description=(
            f"{APP_NAME} — изображения, анимации и видео "
            "в уровни Geometry Dash 2.2"
        ),
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    p.add_argument("source", help="Изображение, GIF, WebP, APNG или видео")
    p.add_argument("-o", "--output", help="Путь к .gmd")
    defaults = Settings()
    for name, kind, desc in [
        ("objects", int, "Все объекты, включая триггеры"),
        ("per_frame", int, "Потолок деталей каждого кадра"),
        ("min_detail", int, "Резерв объектов для подбора числа кадров"),
        ("resolution", int, "Сетка по длинной стороне"),
        ("colors", int, "Размер общей палитры"),
        ("tolerance", float, "Порог упрощения однотонных участков"),
        (
            "fps",
            float,
            "Частота выборки, 0 — исходная. "
            "Авто — 10 для видео и исходная для GIF",
        ),
        ("start", float, "С какой секунды начать"),
        ("duration", float, "Сколько секунд взять, 0 до конца"),
        ("split", float, "Секунд на отдельный уровень, 0 без разделения"),
        ("max_frames", int, "До 500 кадров в файле"),
        ("width", float, "Ширина в клетках"),
        ("height", float, "Высота в клетках"),
        ("bottom", float, "Нижний отступ"),
        ("background", str, "Цвет фона в HEX"),
        ("title", str, "Имя уровня в GD"),
    ]:
        p.add_argument(
            "--" + name.replace("_", "-"),
            type=kind,
            default=getattr(defaults, name),
            help=desc,
        )
    p.add_argument(
        "--once",
        action="store_false",
        dest="loop",
        help="Остановиться на последнем кадре",
    )
    preview = p.add_mutually_exclusive_group()
    preview.add_argument(
        "--preview",
        action="store_true",
        help="Сохранить GIF результата",
    )
    preview.add_argument(
        "--no-preview",
        action="store_false",
        dest="preview",
        help="Не сохранять GIF (по умолчанию)",
    )
    p.set_defaults(preview=defaults.preview)
    p.add_argument(
        "--report",
        action="store_true",
        dest="save_report",
        help="Сохранить отчёт JSON рядом с уровнем",
    )
    p.add_argument(
        "--overwrite",
        action="store_true",
        help="Заменить существующие результаты",
    )
    args = vars(p.parse_args())
    source = Path(args.pop("source"))
    out = args.pop("output") or source.with_name(source.stem + "_GD.gmd")
    for r in convert(source, out, Settings(**args)):
        print(
            f"{r['file']} | {r['duration_s']} s | {r['frames']} frames | "
            f"{r['objects']} objects | {r['bytes']} bytes | {r['elapsed']} s"
        )
