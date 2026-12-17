import re
import time
from dataclasses import asdict
from functools import partial
from pathlib import Path

from src import APP_NAME

from .art import partition, quantize
from .level import controls, serialize, verify
from .media import SUPPORTED_EXTENSIONS, parts
from .output import animation, write_files


def convert(
    source, output, cfg, progress=lambda _: None, cancel=lambda: None,
    *, tr=str.format,
):
    src = Path(source).expanduser().resolve()
    dst = Path(output).expanduser().with_suffix(".gmd")
    dst = dst.parent.resolve() / dst.name

    bg = cfg.validate(tr=tr)
    if not src.is_file():
        raise FileNotFoundError(
            tr("Source file not found: {path}", path=src)
        )
    if src.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            tr("Select an image, animation (GIF, WebP, APNG), or video.")
        )

    reports = []
    t0 = time.perf_counter()
    offset = cfg.start
    progress(tr("Reading file…"))

    for index, (batch, sampled) in enumerate(
        parts(src, cfg, bg, cancel, progress, tr=tr), 1
    ):
        cancel()
        tail = f"_{index:03d}" if cfg.split else ""
        target = dst.with_name(dst.stem + tail + ".gmd")

        n = len(batch)
        raw_duration = sum(f.seconds for f in batch)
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
                tr("Increase the object limit or reduce the number of frames.")
            )

        groups = []
        for i, f in enumerate(batch):
            cancel()
            progress(
                tr(
                    "Part {part} · frame {frame} of {total}",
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
                    "Frame size changes within a part. "
                    "Split it at the size change."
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

        progress(tr("Saving output…"))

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
            tr("No frames in the selected range. Check the start time.")
        )
    return reports
