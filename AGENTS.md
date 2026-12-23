# Media2GMD

Media2GMD converts images, animations, and videos locally into Geometry
Dash 2.2 levels for import through GDShare. The interface uses PyQt6.
The converter uses Pillow for images, PyAV for video, and NumPy for frame
processing. Dependencies are listed in `requirements.txt`.

## Project structure

- `main.py` is the entry point for `Media2GMD.cmd`, the GUI, and the CLI.
- `src/cli.py` defines the command-line arguments.
- `config.py` contains named constants, including resource paths, media
  extensions, and setting ranges. Keep it independent of Qt.
- `src/converter/settings.py` defines conversion defaults and validation.
- `src/converter/core.py` runs the conversion pipeline. `media.py` reads
  frames and their timings, `art.py` simplifies images, `level.py` builds
  and validates GMD files, and `output.py` saves the results.
- `src/ui/app.py` starts the Qt application and loads the stylesheet
  and icon. The main window and advanced settings load their matching
  `.ui` forms with `uic.loadUi`. The forms and `style.css` live in
  `src/ui/resources/`. The drop zone and worker have their own modules
  in `src/ui/`.

## Development guidelines

- Follow PEP 8. Use four spaces for indentation, at most 79 characters
  per line.
- Use one blank line between distinct groups of imports and between
  logical blocks inside functions and scripts. Separate setup,
  validation, processing, and output where those steps are present.
  Keep statements that perform the same step together.
- Use two blank lines between top-level Python function and class
  definitions and one blank line between methods. Separate adjacent
  QSS rules and distinct SVG sections with one blank line.
- In the Qt layer, follow the Sayte project conventions. Use `initUI`
  for window setup, connect signals directly, name new internal methods
  in camelCase, and keep imports on individual lines. Use Qt Designer
  to edit the window layouts and Python to set values from `Settings`.
- Keep the converter independent of Qt. Use the shared values and ranges
  from `Settings` and `config.py` in the GUI, CLI, and frame processing.
- Use short English labels in the GUI. Keep media selection, the output
  path, and the object limit in the main window. Put the remaining fields
  in Advanced Settings. Run conversions in a worker thread.
- Write the JSON report only when `save_report` is enabled. Protect the
  source file when overwriting outputs. When splitting a conversion, keep
  completed parts even after cancellation. Export levels as `.gmd` files
  for GDShare and count triggers toward the total object limit.
- Make small commits with short messages. Start each message with `add`,
  `remove`, or `update`.

## Verification

Run `python main.py --help` and check that `Media2GMD.cmd` launches. Use
a temporary directory to test conversion. Check the `.gmd` output for
both a still image and an animation, and verify JSON output with the
report checkbox disabled and enabled. After GUI changes, test drag and
drop and cancellation.
