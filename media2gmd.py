"""Run Media2GMD with a file for the CLI or without one for the GUI."""

import sys

from vid2gmd import APP_NAME
from vid2gmd.cli import cli
from vid2gmd.converter.core import convert
from vid2gmd.converter.settings import Settings

__all__ = ["APP_NAME", "Settings", "cli", "convert"]


def main():
    if len(sys.argv) == 1:
        from vid2gmd.ui.window import launch

        return launch()

    try:
        cli()
    except (OSError, RuntimeError, ValueError, ImportError) as exc:
        print(f"Ошибка: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
