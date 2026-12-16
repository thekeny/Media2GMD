"""Render the GIF preview and write conversion outputs."""

import json
import os
import tempfile
from itertools import count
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


def _publish_new_files(staging, targets):
    publish = os.rename if os.name == "nt" else os.link
    written = []
    try:
        for target in targets:
            publish(staging / target.name, target)
            written.append(target)
    except OSError:
        for target in reversed(written):
            target.unlink(missing_ok=True)
        raise


def write_files(
    path, blob, report, preview, overwrite, *, source, tr=translate,
):
    suffixes = [path.suffix]
    if report is not None:
        suffixes.append(".json")
    if preview is not None:
        suffixes.append(".gif")

    path.parent.mkdir(parents=True, exist_ok=True)
    for number in count():
        candidate = path
        if number:
            candidate = path.with_stem(f"{path.stem} ({number})")
        targets = [candidate.with_suffix(suffix) for suffix in suffixes]

        if overwrite:
            for target in targets:
                if target.resolve() == source:
                    raise ValueError(
                        tr(
                            "Результат совпадает с исходником — {name}. "
                            "Укажите другое имя результата.",
                            name=target.name,
                        )
                    )
        elif any(os.path.lexists(target) for target in targets):
            continue

        with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
            staging = Path(tmp)
            level = staging / candidate.name
            level.write_bytes(blob)
            if report is not None:
                data = dict(report, file=str(candidate))
                level.with_suffix(".json").write_text(
                    json.dumps(data, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
            if preview is not None:
                preview(level.with_suffix(".gif"))
            if overwrite:
                for target in targets:
                    os.replace(staging / target.name, target)
            else:
                try:
                    _publish_new_files(staging, targets)
                except FileExistsError:
                    continue
        return candidate
