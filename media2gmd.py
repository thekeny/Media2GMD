"""Media2GMD. Run without arguments for the desktop app."""

import argparse
import json
import math
import os
import re
import sys
import tempfile
import time
from dataclasses import asdict, dataclass
from functools import partial
from pathlib import Path

from PIL import Image, ImageDraw

from art import partition, quantize
from level import controls, serialize, verify
from media import SUPPORTED_EXTENSIONS, parts

APP_NAME = "Media2GMD"


@dataclass
class Settings:
    objects: int = 6500
    per_frame: int = 1200
    min_detail: int = 70
    resolution: int = 96
    colors: int = 128
    tolerance: float = 3
    width: float = 4
    height: float = 4
    bottom: float = 1.1
    fps: float | None = None
    start: float = 0
    duration: float = 0
    split: float = 0
    max_frames: int = 240
    background: str = "#000000"
    loop: bool = True
    preview: bool = True
    title: str = ""
    overwrite: bool = False

    def validate(self):
        for key, lo, hi in [
            ("objects", 60, 500000),
            ("per_frame", 1, 65536),
            ("min_detail", 1, 65536),
            ("resolution", 16, 256),
            ("colors", 2, 256),
            ("tolerance", 0, 255),
            ("width", 0.5, 16),
            ("height", 0.5, 9),
            ("bottom", 0, 8),
            ("fps", 0, 60),
            ("start", 0, 86400),
            ("duration", 0, 86400),
            ("split", 0, 86400),
            ("max_frames", 1, 500),
        ]:
            v = getattr(self, key)
            if key == "fps" and v is None:
                continue
            if not lo <= v <= hi or not math.isfinite(v):
                raise ValueError(f"{key} — допустимо от {lo} до {hi}.")
        if self.split and self.split < 0.1:
            raise ValueError("Длина части должна быть не меньше 0,1 с.")
        if not re.fullmatch(r"#?[0-9a-fA-F]{6}", self.background):
            raise ValueError("Цвет фона задаётся как #000000.")
        if self.bottom + self.height > 9:
            raise ValueError(
                "Высота и нижний отступ вместе не должны превышать 9 клеток."
            )
        return tuple(bytes.fromhex(self.background.lstrip("#")))


def animation(rects, palette, size, delays, bg, loop, path):
    images = []
    w, h = size
    k = max(1, min(4, 288 // max(w, h)))
    for rs in rects:
        im = Image.new("RGB", (w * k, h * k), bg)
        draw = ImageDraw.Draw(im)
        for x, y, r, b, cc in rs:
            draw.rectangle(
                (x * k, y * k, (x + r) * k - 1, (y + b) * k - 1),
                fill=tuple(palette[cc]),
            )
        images.append(im.quantize(256, dither=Image.Dither.NONE))
    times = []
    acc = 0.0
    done = 0
    for delay in delays:
        acc += 100 * delay
        cs = max(1, round(acc) - done)
        times.append(min(655350, cs * 10))
        done += cs
    images[0].save(
        path,
        format="GIF",
        save_all=True,
        append_images=images[1:],
        duration=times,
        optimize=False,
        disposal=2,
        **({"loop": 0} if loop else {}),
    )


def write_files(path, blob, report, preview, overwrite):
    targets = [path, path.with_suffix(".json")]
    if preview:
        targets.append(path.with_suffix(".gif"))
    for t in targets:
        if t.exists() and not overwrite:
            raise FileExistsError(
                f"Файл уже есть — {t.name}. Измените имя или включите перезапись."
            )
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        temps = [Path(tmp) / t.name for t in targets]
        temps[0].write_bytes(blob)
        temps[1].write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        if preview:
            preview(temps[2])
        for a, b in zip(temps, targets):
            if overwrite:
                os.replace(a, b)
            elif os.name == "nt":
                os.rename(a, b)
            else:
                os.link(a, b)


def convert(source, output, cfg, progress=lambda _: None, cancel=lambda: None):
    src = Path(source).expanduser().resolve()
    dst = Path(output).expanduser().resolve().with_suffix(".gmd")
    bg = cfg.validate()
    if not src.is_file():
        raise FileNotFoundError(f"Не найден исходный файл — {src}")
    if src.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError("Выберите изображение, анимацию (GIF, WebP, APNG) или видео.")
    reports = []
    t0 = time.perf_counter()
    offset = cfg.start
    progress("Чтение файла…")
    for index, (batch, sampled) in enumerate(parts(src, cfg, bg, cancel, progress), 1):
        cancel()
        tail = f"_{index:03d}" if cfg.split else ""
        target = dst.with_name(dst.stem + tail + ".gmd")
        if (
            src in (target, target.with_suffix(".json"), target.with_suffix(".gif"))
            and cfg.preview
        ):
            raise ValueError(
                "Предпросмотр совпадает с исходником. Укажите другое имя результата."
            )
        n = len(batch)
        raw_duration = sum(f.seconds for f in batch)
        # Distribute rounding errors across the sequence, with 0.1 ms GD timing resolution.
        delays = []
        total, done = 0.0, 0
        for f in batch:
            total += f.seconds
            dt = max(1, round(total * 10000) - done)
            delays.append(dt / 10000)
            done += dt
        reserve = len(controls(cfg, n, delays))
        available = cfg.objects - reserve
        if available < n:
            raise ValueError("Увеличьте лимит объектов или уменьшите число кадров.")
        groups = []
        for i, f in enumerate(batch):
            cancel()
            progress(f"Часть {index} · кадр {i + 1} из {n}")
            limit = min(cfg.per_frame, available // (n - i))
            g = partition(f.rgb, limit, cfg.tolerance, bg)
            groups.append(g)
            available -= len(g)
        palette, rects = quantize(groups, cfg.colors, bg)
        shape = batch[0].rgb.shape
        if any(f.rgb.shape != shape for f in batch):
            raise ValueError(
                "Размер кадра меняется внутри фрагмента. Разделите его по смене разрешения."
            )
        title = re.sub("[^a-zA-Z0-9 _-]", "", cfg.title or dst.stem).strip() or APP_NAME
        title = title[: 20 - len(tail)] + tail
        blob, count = serialize(cfg, title, bg, palette, rects, shape, delays)
        verify(blob)
        cancel()
        report = {
            "file": str(target),
            "source": src.name,
            "start_s": round(offset, 5),
            "duration_s": round(raw_duration, 5),
            "samples": sampled,
            "frames": n,
            "delays_s": delays,
            "objects": count,
            "controls": reserve,
            "art_per_frame": list(map(len, rects)),
            "colors": len(palette),
            "grid": [shape[1], shape[0]],
            "bytes": len(blob),
            "settings": asdict(cfg),
        }
        progress("Сохранение уровня и отчёта…")

        preview = partial(
            animation, rects, palette, (shape[1], shape[0]), delays, bg, cfg.loop
        )

        write_files(
            target, blob, report, preview if cfg.preview else None, cfg.overwrite
        )
        report["elapsed"] = round(time.perf_counter() - t0, 3)
        reports.append(report)
        offset += raw_duration
        t0 = time.perf_counter()
    if not reports:
        raise ValueError(
            "Нет кадров в выбранном диапазоне. Проверьте начало фрагмента."
        )
    return reports


def cli():
    p = argparse.ArgumentParser(
        description=f"{APP_NAME} — изображения, анимации и видео в уровни Geometry Dash 2.2",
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
            "Частота выборки, 0 — исходная. Авто — 10 для видео и исходная для GIF",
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
    p.add_argument(
        "--no-preview", action="store_false", dest="preview", help="Не сохранять GIF"
    )
    p.add_argument(
        "--overwrite", action="store_true", help="Заменить существующие результаты"
    )
    args = vars(p.parse_args())
    source = Path(args.pop("source"))
    out = args.pop("output") or source.with_name(source.stem + "_GD.gmd")
    for r in convert(source, out, Settings(**args)):
        print(
            f"{r['file']} | {r['duration_s']} s | {r['frames']} frames | {r['objects']} objects | {r['bytes']} bytes | {r['elapsed']} s"
        )


if __name__ == "__main__":
    if len(sys.argv) == 1:
        from gui import launch

        launch()
    else:
        try:
            cli()
        except (OSError, RuntimeError, ValueError, ImportError) as exc:
            print(f"Ошибка: {exc}", file=sys.stderr)
            sys.exit(1)
