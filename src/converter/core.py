"""Run the conversion pipeline and collect per-level results."""

import re
import time
from dataclasses import asdict
from functools import partial
from pathlib import Path

from src import APP_NAME
from src.i18n import translate

from .art import partition, quantize
from .level import controls, serialize, verify
from .media import SUPPORTED_EXTENSIONS, parts
from .output import animation, write_files


def convert(
    source, output, cfg, progress=lambda _: None, cancel=lambda: None,
    *, tr=translate,
):
    src = Path(source).expanduser().resolve()
    dst = Path(output).expanduser().with_suffix(".gmd")
    dst = dst.parent.resolve() / dst.name
    bg = cfg.validate(tr=tr)
    if not src.is_file():
        raise FileNotFoundError(
            tr("Не найден исходный файл — {path}", path=src)
        )
    if src.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            tr("Выберите изображение, анимацию (GIF, WebP, APNG) или видео.")
        )
    reports = []
    t0 = time.perf_counter()
    offset = cfg.start
    progress(tr("Чтение файла…"))
    for index, (batch, sampled) in enumerate(
        parts(src, cfg, bg, cancel, progress, tr=tr), 1
    ):
        cancel()
        tail = f"_{index:03d}" if cfg.split else ""
        target = dst.with_name(dst.stem + tail + ".gmd")
        n = len(batch)
        raw_duration = sum(f.seconds for f in batch)
        # Spread rounding errors across frames at GD's 0.1 ms resolution.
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
            raise ValueError(
                tr("Увеличьте лимит объектов или уменьшите число кадров.")
            )
        groups = []
        for i, f in enumerate(batch):
            cancel()
            progress(
                tr(
                    "Часть {part} · кадр {frame} из {total}",
                    part=index, frame=i + 1, total=n,
                )
            )
            limit = min(cfg.per_frame, available // (n - i))
            g = partition(f.rgb, limit, cfg.tolerance, bg)
            groups.append(g)
            available -= len(g)
        palette, rects = quantize(groups, cfg.colors, bg)
        shape = batch[0].rgb.shape
        if any(f.rgb.shape != shape for f in batch):
            raise ValueError(
                tr(
                    "Размер кадра меняется внутри фрагмента. "
                    "Разделите его по смене разрешения."
                )
            )
        title = (
            re.sub("[^a-zA-Z0-9 _-]", "", cfg.title or dst.stem).strip()
            or APP_NAME
        )
        title = title[: 20 - len(tail)] + tail
        blob, count = serialize(
            cfg, title, bg, palette, rects, shape, delays, tr=tr
        )
        verify(blob, tr=tr)
        cancel()
        report = {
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
        progress(tr("Сохранение результата…"))

        preview = partial(
            animation,
            rects,
            palette,
            (shape[1], shape[0]),
            delays,
            bg,
            cfg.loop,
        )

        saved_path = write_files(
            target,
            blob,
            report if cfg.save_report else None,
            preview if cfg.preview else None,
            cfg.overwrite,
            source=src,
            tr=tr,
        )
        report["file"] = str(saved_path)
        report["elapsed"] = round(time.perf_counter() - t0, 3)
        reports.append(report)
        offset += raw_duration
        t0 = time.perf_counter()
    if not reports:
        raise ValueError(
            tr("Нет кадров в выбранном диапазоне. Проверьте начало фрагмента.")
        )
    return reports
