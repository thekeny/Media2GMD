
<div align="center">

<img src="./images/icon.svg" alt="Media2GMD icon" width="200">

# Media2GMD

</div>

Media2GMD converts images, animations, and videos into local Geometry Dash 2.2 levels for import with GDShare. It processes files on your computer. The source audio track is omitted.

- **Images** — PNG, JPG, JPEG, BMP, and WebP.
- **Animations** — GIF, APNG, and animated WebP.
- **Videos** — MP4, M4V, MOV, AVI, WebM, MKV, TS, MPEG, MPG, FLV, WMV, M2TS, and OGV. Video decoding depends on codec support in PyAV.

Levels contain colored rectangles, and the player stays visible during playback. The ground (G and G2) is black, its line (Line) is white, and the level uses the built-in Stereo Madness track. Animated levels use Toggle and Spawn triggers.

## Preview

<p align="center">
  <img src="./images/media2gmd-preview.png" alt="Media2GMD window with a video selected" width="384">
  <img src="./images/geometry-dash-preview.gif" alt="Converted animation playing in Geometry Dash" width="346">
</p>

## Quick start on Windows

1. Double-click **Media2GMD.cmd**. Follow the Python setup below if dependencies are missing.
2. Drag an image, animation, or video onto the file picker, or click it to browse.
3. Adjust the object limit if needed. Other options are under **Advanced settings**.
4. Click **Create .gmd**. By default, the result is saved beside the source with the `_GD` suffix. Click **Browse…** to choose a different location.
5. Import the `.gmd` file with GDShare and press Play. Frames overlap in the editor and switch according to their triggers during playback.

To export a GIF alongside the level, check **GIF** below the output path. GIF frame delays are rounded to hundredths of a second. Check **JSON report** to save object counts and timings. When splitting is enabled, each part gets its own files and the window previews the first part if GIF export is enabled.

If an output name is taken, the converter adds the first available number before the extension, such as `Art (1).gmd` or `Art (2).gmd`. The GIF and JSON, when enabled, use the same numbered name with their own extensions. To replace existing files, check **Overwrite** below the output path.

## Settings

| Setting | Effect |
|---|---|
| Objects per level | Strict limit of 60–500,000 objects per `.gmd`, including rectangles and triggers. Actual game performance varies. |
| Maximum per frame | Strict limit on the number of rectangles in each frame. |
| Detail reserve per frame | Guides frame selection. Increase it for more detail or decrease it for more frequent frame changes. A solid-color frame may use fewer objects. |
| Grid | Uses 16–256 samples along the longer side of the canvas. Solid-color areas are merged. |
| Colors and simplification | Uses a shared palette of 2–256 colors per part. A higher simplification threshold discards subtle color differences. |
| Frame rate | Auto preserves delays for GIF, APNG, and WebP and samples video at up to 10 fps. Use 0 for the source rate or set a limit up to 60 fps. |
| Start and duration | In seconds. A duration of 0 uses the rest of the file. |
| Part length | Use 0 to export one `.gmd`. A positive value exports independently playable levels with suffixes `_001`, `_002`, and so on. |
| Frames per level | 1–500, with a default of 240. If the object budget is tight, the converter reduces the frame count while preserving the total duration. A single remaining frame makes the level static. |
| Loop | Turn it off to hold the final frame. |
| Size and offset | The default canvas is 4 × 4 tiles with a bottom offset of 1.1 tiles. The converter preserves the aspect ratio. Height and offset can total up to 9 tiles. The edges of wide art may be cropped on narrow screens. |
| Background | Six hexadecimal digits. Transparent images are composited onto this color. The Geometry Dash background texture may differ from the GIF. |
| Level name | Up to 20 ASCII letters, digits, spaces, hyphens, and underscores. Output filenames support Cyrillic. |

**For a short animation**, start with 6,500 objects and Auto frame rate. If the game slows down or returns to the menu, lower the object limit and shorten the parts.

**For a long video**, one minute at 10 fps gives 600 frames. With a 6,500-object budget, try 5–10 second parts, increase the object limit, or lower the frame rate. The report lists the number of samples before merging and the final number of frames. Consecutive identical frames are merged. Compression is easier to notice on text and faces.

In the editor, group 900 contains the artwork. Frame groups start at 11 and switching groups start at 1001. Check for group and color conflicts when copying the artwork into another project.

## Running with Python

Use 64-bit Python 3.11 or 3.12. To install the dependencies in a virtual environment, run these commands from the project directory.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\Media2GMD.cmd
```

The commands below assume `python` has the dependencies installed. On Windows, you can pass the same arguments to `.\Media2GMD.cmd`.

```powershell
python main.py
python main.py "picture.png" -o "Art.gmd" --width 6 --height 4
python main.py "lottie.gif" -o "Lottie.gmd" --objects 6500 --width 4 --height 4
python main.py "video.mp4" -o "Clip.gmd" --start 2 --duration 6 --fps 10 --objects 14000 --width 8 --height 5
python main.py "long.mp4" --split 10 --max-frames 120 --per-frame 600 --objects 16000 --fps 10
python main.py --help
```

Use `--once` to hold the final frame, `--preview` to export a GIF, `--report` to save a JSON report, and `--overwrite` to replace existing output files. If you cancel a conversion, completed parts remain on disk.
