"""Render the GIF preview and write conversion outputs."""

import json
import os
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

from src.i18n import translate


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


def write_files(
    path, blob, report, preview, overwrite, *, source, tr=translate,
):
    report_path = path.with_suffix(".json") if report is not None else None
    preview_path = path.with_suffix(".gif") if preview is not None else None
    targets = [
        target for target in (path, report_path, preview_path) if target
    ]
    for target in targets:
        if target.resolve() == source:
            raise ValueError(
                tr(
                    "Результат совпадает с исходником — {name}. "
                    "Укажите другое имя результата.",
                    name=target.name,
                )
            )
        if target.exists() and not overwrite:
            raise FileExistsError(
                f"Файл уже есть — {target.name}. "
                "Измените имя или включите перезапись."
            )
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        staging = Path(tmp)
        (staging / path.name).write_bytes(blob)
        if report_path is not None:
            (staging / report_path.name).write_text(
                json.dumps(report, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        if preview_path is not None:
            preview(staging / preview_path.name)
        for target in targets:
            temporary = staging / target.name
            if overwrite:
                os.replace(temporary, target)
            elif os.name == "nt":
                os.rename(temporary, target)
            else:
                os.link(temporary, target)
