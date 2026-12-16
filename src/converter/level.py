"""Serialize local Geometry Dash 2.2 levels with timings in seconds."""

import gzip
from base64 import urlsafe_b64decode, urlsafe_b64encode
from xml.etree import ElementTree as ET

from src.i18n import translate


def fmt(value):
    return f"{value:.4f}".rstrip("0").rstrip(".") or "0"


def pack(d):
    return ",".join(str(v) for item in d.items() for v in item)


def pairs(s, *, tr=translate):
    v = s.split(",")
    if len(v) % 2:
        raise ValueError(tr("Непарные поля в строке GD."))
    return dict(zip(v[::2], v[1::2]))


def controls(cfg, n, delays):
    out = []

    def emit(kind, x, y, props):
        out.append(pack({1: kind, 2: x, 3: y, **props}))

    # Hide both players with an Options trigger.
    emit(2899, -75, 345, {36: 1, 162: 1, 163: 1})
    if n == 1:
        return out
    # Group 11+i is a pose, 1001+i turns that pose off and the next one on.
    for i in range(1, n):
        emit(1049, -45, 345 + 30 * i, {36: 1, 51: 11 + i})
    emit(1268, -15, 345, {36: 1, 51: 1001, 63: fmt(delays[0])})
    for i in range(n if cfg.loop else n - 1):
        next_i = (i + 1) % n
        row, col = i % 50, i // 50
        y, x = 405 + 30 * row, 45 + col * 135
        opts = {57: 1001 + i, 62: 1, 87: 1, 36: 1}
        emit(1049, x, y, {**opts, 51: 11 + i})
        emit(1049, x + 40, y, {**opts, 51: 11 + next_i, 56: 1})
        if cfg.loop or next_i < n - 1:
            emit(
                1268,
                x + 80,
                y,
                {**opts, 51: 1001 + next_i, 63: fmt(delays[next_i])},
            )
    return out


def serialize(cfg, title, bg, palette, rects, shape, delays, *, tr=translate):
    channels = {
        1000: bg,
        1001: (0, 0, 0),  # G
        1009: (0, 0, 0),  # G2
        1002: (255, 255, 255),  # Line
        1004: (166, 225, 255),
        1003: (36, 95, 164),
        301: (176, 228, 255),
        302: (52, 117, 185),
    }
    channels.update({i + 1: rgb for i, rgb in enumerate(palette)})
    colors = "".join(
        f"1_{r}_2_{g}_3_{b}_11_255_12_255_13_255_4_-1_6_{ch}_7_1_15_1_18_0_8_1|"
        for ch, (r, g, b) in channels.items()
    )
    header = (
        "kS38,"
        + colors
        + ",kA13,0,kA15,0,kA16,0,kA14,,kA6,0,kA7,0,kA25,0,kA17,0,kA18,0,"
        "kS39,0,kA2,0,kA3,0,kA8,0,kA4,0,kA9,0,kA10,0,kA22,1,kA23,0,kA24,0,kA27,1,"
        "kA40,0,kA41,0,kA42,0,kA28,0,kA29,0,kA31,0,kA32,0,kA36,0,kA43,0,kA33,0,"
        "kA34,0,kA35,0,kA37,0,kA38,0,kA39,0,kA19,0,kA26,0,kA20,0,kA21,0,kA11,0"
    )
    objs = controls(cfg, len(rects), delays)
    h, w = shape[:2]
    s = min((cfg.width - 0.0012) / w, (cfg.height - 0.0012) / h)
    cx, cy = 210, 30 * cfg.bottom + 15 * s * h
    for i, rs in enumerate(rects):
        for x, y, r, b, cc in rs:
            xx = fmt(cx + (2 * x + r - w) * 15 * s)
            yy = fmt(cy - (2 * y + b - h) * 15 * s)
            objs.append(
                f"1,211,2,{xx},3,{yy},20,{1 + i % 99},21,{cc + 1},"
                f"24,-3,25,1,57,{11 + i}.900,64,1,67,1,96,1,"
                f"128,{fmt(s * r + 0.001)},129,{fmt(s * b + 0.001)}"
            )
    if len(objs) > cfg.objects:
        raise RuntimeError(
            tr(
                "Лимит объектов превышен — {count} / {limit}.",
                count=len(objs),
                limit=cfg.objects,
            )
        )
    raw = (header + ";" + ";".join(objs) + ";").encode()
    pl = ET.Element("plist", version="1.0", gjver="2.0")
    d = ET.SubElement(pl, "dict")
    values = [
        ("CEK", 4),
        (23, 5),
        (2, title),
        (
            4,
            urlsafe_b64encode(
                gzip.compress(raw, mtime=0, compresslevel=5)
            ).decode(),
        ),
        (13, True),
        (21, 2),
        (16, 1),
        (17, 22),
        (8, 0),  # Official song: Stereo Madness.
        (50, 47),
        (48, len(objs)),
        ("I1", 36.0),
        ("I2", 72.0),
        ("I3", 0.64),
        ("I7", -1),
    ]
    for k, v in values:
        ET.SubElement(d, "k").text = "k" + str(k)
        if v is True:
            ET.SubElement(d, "t")
        else:
            ET.SubElement(
                d, {str: "s", int: "i", float: "r"}[type(v)]
            ).text = str(v)
    return b'<?xml version="1.0"?>' + ET.tostring(pl, encoding="utf-8"), len(
        objs
    )


def verify(data, *, tr=translate):
    """Check the XML, compressed data, mode and declared object count."""
    root = ET.fromstring(data).find("dict")
    tags = {k.text: v.text for k, v in zip(root[::2], root[1::2])}
    raw = gzip.decompress(urlsafe_b64decode(tags["k4"])).decode().strip(";")
    header, *body = raw.split(";")
    if (
        len(body) != int(tags["k48"])
        or pairs(header, tr=tr).get("kA22") != "1"
    ):
        raise ValueError(
            tr("Ошибка проверки количества объектов или режима GD.")
        )
    return tags, header, body
