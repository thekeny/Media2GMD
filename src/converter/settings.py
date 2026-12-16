"""Configuration shared by the desktop and command-line interfaces."""

import math
import re
from dataclasses import dataclass

from src.i18n import translate

SETTING_RANGES = {
    "objects": (60, 500000),
    "per_frame": (1, 65536),
    "min_detail": (1, 65536),
    "resolution": (16, 256),
    "colors": (2, 256),
    "tolerance": (0, 255),
    "width": (0.5, 16),
    "height": (0.5, 9),
    "bottom": (0, 8),
    "fps": (0, 60),
    "start": (0, 86400),
    "duration": (0, 86400),
    "split": (0, 86400),
    "max_frames": (1, 500),
}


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
    preview: bool = False
    title: str = ""
    overwrite: bool = False
    save_report: bool = False

    def validate(self, *, tr=translate):
        for key, (minimum, maximum) in SETTING_RANGES.items():
            value = getattr(self, key)
            if key == "fps" and value is None:
                continue
            if not minimum <= value <= maximum or not math.isfinite(value):
                raise ValueError(
                    tr(
                        "{key} — допустимо от {minimum} до {maximum}.",
                        key=key,
                        minimum=minimum,
                        maximum=maximum,
                    )
                )
        if self.split and self.split < 0.1:
            raise ValueError(tr("Длина части должна быть не меньше 0,1 с."))
        if not re.fullmatch(r"#?[0-9a-fA-F]{6}", self.background):
            raise ValueError(tr("Цвет фона задаётся как #000000."))
        if self.bottom + self.height > 9:
            raise ValueError(
                tr(
                    "Высота и нижний отступ вместе "
                    "не должны превышать 9 клеток."
                )
            )
        return tuple(bytes.fromhex(self.background.lstrip("#")))
