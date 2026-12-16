"""Render the GIF preview and write conversion outputs."""

import json
import os
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw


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
                f"Файл уже есть — {t.name}. "
                "Измените имя или включите перезапись."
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
