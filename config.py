from pathlib import Path

APP_NAME = "Media2GMD"
DESKTOP_ID = "io.github.thekeny.Media2GMD"

ROOT_DIR = Path(__file__).resolve().parent
UI_RESOURCES = ROOT_DIR / "src" / "ui" / "resources"
MAIN_UI_PATH = UI_RESOURCES / "window.ui"
SETTINGS_UI_PATH = UI_RESOURCES / "settings_dialog.ui"
STYLE_PATH = UI_RESOURCES / "style.css"
ICON_PATH = ROOT_DIR / "images" / "icon.svg"

QT_STYLE = "Fusion"
PREVIEW_WIDTH = 360
PREVIEW_HEIGHT = 124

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
