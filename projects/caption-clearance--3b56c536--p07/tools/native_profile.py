"""Measure region-test bounds and compare cue rasters to a native wrapping reference."""
from pathlib import Path
import tempfile

from PIL import Image, ImageChops
from playwright.sync_api import Error as BrowserError

from clearance import config, generated_settings, options, parse
from tools.probe_native import film, measure


def timestamp(sec):
    return f"{sec // 3600:02}:{sec // 60 % 60:02}:{sec % 60:02}.000"


def raster(path, rect):
    with Image.open(path) as png:
        return png.convert("RGB").crop(rect)


def equal_paint(ref, actual):
    return ref.size == actual.size and ImageChops.difference(ref, actual).getbbox() is None


def calibrate(source, data):
    _, cues, has_style = parse(source)
    _, overrides = config(data, len(cues))
    entries = []
    for cue in cues:
        placements, mode = options(cue, overrides.get(str(cue.index), {}), has_style)
        if not placements or mode == "editor-measured lock":
            continue
        # Remove only the vertical anchor; the reference wraps natively at the same width.
        reference = " ".join(t for t in cue.settings.split() if not t.startswith("line:"))
        entries.append((cue, "reference", reference))
        for pose, _ in placements:
            settings = cue.settings.strip() if pose == "locked" else generated_settings(pose) + " align:center"
            entries.append((cue, pose, settings))
    result = {"renderer": None, "viewport": [640, 360], "device_scale_factor": 1, "padding_px": 2,
              "method": "translated RGB crop identity against an unanchored same-width native reference",
              "cues": {}}
    if not entries:
        return result
    with tempfile.TemporaryDirectory(prefix="clearance-profile-") as temporary:
        root = Path(temporary)
        # One second per sample. Grouping by 1–3 slots per cue preserves reference order.
        # Keep generated media short and discard raw check images at the end of each batch.
        refs = {}
        for offset in range(0, len(entries), 90):
            batch = entries[offset:offset + 90]
            with tempfile.TemporaryDirectory(dir=root) as sub:
                dest = Path(sub)
                movie = dest / "reference.webm"
                film(movie, len(batch) + 1)
                blocks = ["WEBVTT"]
                for i, (cue, pose, setting) in enumerate(batch):
                    timing = f"{timestamp(i)} --> {timestamp(i+1)}" + (" " + setting if setting else "")
                    blocks.append("\n".join([f"{cue.index}-{pose}", timing, *cue.payload]))
                try:
                    measured = measure("\n\n".join(blocks) + "\n", movie,
                                       [i + .5 for i in range(len(batch))], dest)
                except BrowserError as exc:
                    raise RuntimeError(f"native Chromium profile failed: {exc}") from exc
                result["renderer"] = measured["renderer"]
                for (cue, pose, _), sample in zip(batch, measured["results"], strict=True):
                    box = sample["painted_bbox_px"]
                    pixels = raster(dest / sample["screenshot"], box) if box else None
                    if sample["active_ids"] != [f"{cue.index}-{pose}"]:
                        raise RuntimeError(f"native profile could not activate cue {cue.index}")
                    if pose == "reference":
                        refs = {cue.index: (box, pixels)}
                        continue
                    ref_box, ref = refs[cue.index]
                    complete = bool(ref and pixels and equal_paint(ref, pixels))
                    padded = ([max(0, box[0]-2)/640, max(0, box[1]-2)/360,
                               min(640, box[2]+2)/640, min(360, box[3]+2)/360] if box else None)
                    result["cues"].setdefault(str(cue.index), {})[pose] = {
                        "reference_bbox_px": ref_box, "observed_bbox_px": box,
                        "complete": complete, "padded_paint": padded}
    return result

