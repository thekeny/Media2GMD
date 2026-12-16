"""Run Media2GMD with a file for the CLI or without one for the GUI."""

import sys

from src import APP_NAME
from src.cli import cli
from src.converter.core import convert
from src.converter.settings import Settings

__all__ = ["APP_NAME", "Settings", "cli", "convert"]


def main():
    if len(sys.argv) == 1:
        from src.ui.window import launch

        return launch()

    try:
        cli()
    except (OSError, RuntimeError, ValueError, ImportError) as exc:
        print(f"Ошибка: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
