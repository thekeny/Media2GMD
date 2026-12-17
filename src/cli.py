import argparse
from pathlib import Path

from src import APP_NAME
from src.converter.core import convert
from src.converter.settings import Settings


def cli():
    p = argparse.ArgumentParser(
        description=(
            f"{APP_NAME} converts images, animations, and videos "
            "into Geometry Dash 2.2 levels"
        ),
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )

    p.add_argument("source", help="Image, GIF, WebP, APNG, or video")
    p.add_argument("-o", "--output", help="Path to the output .gmd file")

    defaults = Settings()
    for name, kind, desc in [
        ("objects", int, "Total object limit, including triggers"),
        ("per_frame", int, "Maximum rectangles per frame"),
        ("min_detail", int, "Object reserve per frame for frame selection"),
        ("resolution", int, "Grid size along the longer side"),
        ("colors", int, "Size of the shared color palette"),
        ("tolerance", float, "Threshold for merging similar colors"),
        (
            "fps",
            float,
            "Sampling rate in frames per second. 0 uses the source rate. "
            "Omit to sample video at up to 10 fps and preserve "
            "animation timings.",
        ),
        ("start", float, "Start time in seconds"),
        ("duration", float, "Duration in seconds. Use 0 for the rest."),
        ("split", float, "Seconds per level. Use 0 for a single level."),
        ("max_frames", int, "Maximum frames per level, up to 500"),
        ("width", float, "Width in blocks"),
        ("height", float, "Height in blocks"),
        ("bottom", float, "Bottom margin in blocks"),
        ("background", str, "Background color in HEX"),
        ("title", str, "Level name in Geometry Dash"),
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
        help="Hold the final frame",
    )

    preview = p.add_mutually_exclusive_group()
    preview.add_argument(
        "--preview",
        action="store_true",
        help="Save a GIF preview",
    )
    preview.add_argument(
        "--no-preview",
        action="store_false",
        dest="preview",
        help="Skip the GIF preview",
    )
    p.set_defaults(preview=defaults.preview)

    p.add_argument(
        "--report",
        action="store_true",
        dest="save_report",
        help="Save a JSON report alongside the level",
    )
    p.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace existing output files",
    )

    args = vars(p.parse_args())
    source = Path(args.pop("source"))
    out = args.pop("output") or source.with_name(source.stem + "_GD.gmd")

    for r in convert(source, out, Settings(**args)):
        print(
            f"{r['file']} | {r['duration_s']} s | {r['frames']} frames | "
            f"{r['objects']} objects | {r['bytes']} bytes | {r['elapsed']} s"
        )
