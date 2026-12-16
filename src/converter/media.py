"""Decode frames while preserving animation delays and VFR timestamps."""

import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

from src.i18n import translate

IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp", ".apng")
VIDEO_EXTENSIONS = (
    ".mp4",
    ".m4v",
    ".mov",
    ".avi",
    ".webm",
    ".mkv",
    ".ts",
    ".mpeg",
    ".mpg",
    ".flv",
    ".wmv",
    ".m2ts",
    ".ogv",
)
SUPPORTED_EXTENSIONS = IMAGE_EXTENSIONS + VIDEO_EXTENSIONS


@dataclass
class Frame:
    rgb: np.ndarray
    seconds: float


def _video(path, start, stop, tr):
    import av

    with av.open(str(path)) as src:
        if not src.streams.video:
            raise ValueError(tr("В файле нет видеодорожки."))
        stream = src.streams.video[0]
        stream.thread_type = "AUTO"
        step = 1 / float(stream.average_rate or 25)
        zero = float((stream.start_time or 0) * stream.time_base)
        if start > 1 and stream.start_time is not None:
            try:
                src.seek(
                    int((zero + start) / stream.time_base),
                    stream=stream,
                    backward=True,
                )
            except (av.error.FFmpegError, ValueError):
                src.seek(0)
        prev = None
        t = 0.0
        for f in src.decode(stream):
            ts = (
                float(f.time) - zero
                if f.time is not None
                else (t + step if prev else 0)
            )
            if (
                prev is None
                and stream.start_time is None
                and f.time is not None
            ):
                zero, ts = float(f.time), 0.0
            if prev is not None and ts > t and ts > start:
                yield t, ts, prev
            if ts >= stop:
                return
            if prev is None or ts >= t:
                prev, t = f, ts
        if prev is not None:
            last = (
                float(prev.duration * prev.time_base)
                if prev.duration and prev.time_base
                else step
            )
            yield t, t + last, prev


def _images(path, stop):
    with Image.open(path) as im:
        t = 0.0
        for i in range(getattr(im, "n_frames", 1)):
            im.seek(i)
            im.load()
            dt = (im.info.get("duration") or 100) / 1000.0
            yield t, t + dt, im
            t += dt
            if t >= stop:
                break


def _scale(frame, bounds, matte):
    if isinstance(frame, Image.Image):
        img = ImageOps.exif_transpose(frame.convert("RGBA"))
    else:
        rot = int(getattr(frame, "rotation", 0) or 0) % 360
        w, h = frame.width, frame.height
        bw, bh = bounds[::-1] if rot in (90, 270) else bounds
        s = min(bw / w, bh / h, 1.0)
        w, h = max(1, round(w * s)), max(1, round(h * s))
        alpha = any(c.is_alpha for c in frame.format.components)
        img = Image.fromarray(
            frame.to_ndarray(
                width=w, height=h, format="rgba" if alpha else "rgb24"
            )
        )
        if rot:
            img = img.rotate(rot, expand=True)
    factor = min(bounds[0] / img.width, bounds[1] / img.height)
    target = tuple(max(1, round(v * factor)) for v in img.size)
    img = img.resize(target, Image.Resampling.LANCZOS)
    if img.mode == "RGBA":
        base = Image.new("RGB", img.size, matte)
        base.paste(img, mask=img.getchannel("A"))
        img = base
    return np.array(img, dtype=np.uint8)


def parts(path, cfg, matte, cancel, progress, *, tr=translate):
    """Compact time buckets as frames arrive to bound memory use."""
    stop = cfg.start + cfg.duration if cfg.duration else math.inf
    is_image = Path(path).suffix.lower() in IMAGE_EXTENSIONS
    bounds = tuple(
        max(1, round(v * min(cfg.resolution / max(cfg.width, cfg.height), 90)))
        for v in (cfg.width, cfg.height)
    )
    source = (
        _images(path, stop) if is_image else _video(path, cfg.start, stop, tr)
    )
    fps = cfg.fps if cfg.fps is not None else (0 if is_image else 10)
    step = 1 / fps if fps else 0.0
    span = cfg.split or math.inf
    # One Options trigger and up to four Toggle/Spawn triggers per frame.
    cap = min(
        cfg.max_frames,
        max(1, (cfg.objects - 1) // (min(cfg.min_detail, cfg.per_frame) + 4)),
    )
    batch = []
    part_start = cfg.start
    next_sample = part_start
    stride, count = 1, 0
    decoded = 0
    try:
        for t0, t1, frame in source:
            cancel()
            decoded += 1
            if decoded % 50 == 0:
                progress(
                    tr(
                        "Чтение · {seconds:.1f} с",
                        seconds=max(0, t1 - cfg.start),
                    )
                )
            a, b = max(cfg.start, t0), min(stop, t1)
            if b - a < 1e-8:
                continue
            while b - a > 1e-8:
                end = min(b, part_start + span)
                # Sample at most once per input frame to avoid duplicates.
                take = not step or next_sample < end - 1e-8 or not batch
                if take:
                    at = max(a, next_sample) if step else a
                    if step:
                        next_sample += (
                            max(
                                1, math.ceil((end - next_sample - 1e-8) / step)
                            )
                            * step
                        )
                    if count % stride == 0:
                        rgb = _scale(frame, bounds, matte)
                        if batch:
                            batch[-1].seconds += max(0, at - a)
                        batch.append(Frame(rgb, max(0, end - at)))
                    else:
                        batch[-1].seconds += end - a
                    count += 1
                    if len(batch) > cap * 2:
                        batch = pair_down(batch)
                        stride *= 2
                else:
                    batch[-1].seconds += end - a
                a = end
                if end >= part_start + span - 1e-8:
                    yield compact(batch, cap), count
                    batch = []
                    part_start = end
                    next_sample = end
                    stride, count = 1, 0
            if b >= stop - 1e-8:
                break
        if batch:
            yield compact(batch, cap), count
    finally:
        source.close()


def pair_down(batch):
    for i in range(1, len(batch), 2):
        batch[i - 1].seconds += batch[i].seconds
    return batch[::2]


def compact(batch, cap):
    # Coalesce consecutive identical poses before applying the frame limit.
    merged = []
    for f in batch:
        if merged and np.array_equal(f.rgb, merged[-1].rgb):
            merged[-1].seconds += f.seconds
        else:
            merged.append(f)
    if len(merged) <= cap:
        return merged
    out = []
    for i in range(cap):
        lo, hi = i * len(merged) // cap, (i + 1) * len(merged) // cap
        out.append(
            Frame(merged[lo].rgb, sum(f.seconds for f in merged[lo:hi]))
        )
    return out
