"""Independent forward renderer. Its only inputs are a patch directory and geometry."""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

PAPER = np.array([247, 240, 218], dtype=float)


def read_pack(directory):
    directory = Path(directory)
    meta = json.loads((directory / "geometry.json").read_text())
    if not isinstance(meta, dict) or meta.get("format") != "fore-edge/1":
        raise ValueError("unknown patch format")
    for key in ("leaves", "samples", "face_rows", "tip_rows"):
        if type(meta.get(key)) is not int or not 1 <= meta[key] <= 4096:
            raise ValueError(f"invalid patch geometry: {key}")
    for key, lower, upper in (("length_mm", 20, 235), ("thickness_mm", .05, 1.2), ("ledge_mm", .001, 7)):
        value = meta.get(key)
        if type(value) not in (float, int) or not math.isfinite(value) or not lower <= value <= upper:
            raise ValueError(f"invalid patch geometry: {key}")
    if meta["leaves"] < 2 or meta["samples"] * meta["leaves"] * max(meta["face_rows"], meta["tip_rows"]) > 8_000_000:
        raise ValueError("unsupported atlas dimensions")
    plates = {}
    for surface in ("face", "tip"):
        with Image.open(directory / f"{surface}.png") as im:
            if im.mode != "RGB" or im.size != (meta["samples"], meta["leaves"] * meta[surface + "_rows"]):
                raise ValueError(f"{surface} atlas does not match geometry")
            plates[surface] = np.array(im).reshape(meta["leaves"], meta[surface+"_rows"], im.width, 3)
    return meta, plates


def render(directory, fan, view=None, width=None, measured_thickness=None):
    """Project physical facets; integrate visible area inside each output pixel.

    A shallower fan exposes only the tipward part of each painted recto.
    A steeper fan exposes bare stock behind its inner registration line.
    """
    m, atlas = read_pack(directory)
    if view is None:
        view = fan
    if not all(math.isfinite(a) and 0 <= a < 89 for a in [view, fan]):
        raise ValueError("fan and eye must be in [0,89) degrees")
    length, thick, painted = m["length_mm"], m["thickness_mm"], m["ledge_mm"]
    if measured_thickness is not None:
        thick = measured_thickness
    exposed = thick * math.tan(math.radians(fan))
    horizontal, vertical = math.sin(math.radians(view)), math.cos(math.radians(view))
    pitch = exposed * horizontal + thick * vertical
    width = width or m["samples"]
    height = max(1, round(width * (pitch * m["leaves"]) / length))
    if height * m["samples"] > 10_000_000:
        raise ValueError("projection exceeds the 10 megapixel working budget; use a smaller eye or fan")
    scale = height / (pitch * m["leaves"])
    buffer = np.zeros((height, m["samples"], 3), dtype=float)

    def add(y0, y1, rgb):
        start, end = max(0., y0 * scale), min(float(height), y1 * scale)
        for y in range(max(0, math.floor(start)), min(height, math.ceil(end))):
            amount = min(y+1, end) - max(y, start)
            if amount > 0:
                buffer[y] += amount * rgb

    for i in range(m["leaves"]):
        top = i * pitch
        lip = top + exposed * horizontal
        inner = max(0, exposed - painted)
        add(top, top + inner * horizontal, PAPER)
        for j, stroke in enumerate(atlas["face"][i]):
            # Coordinates measured tipward from the actual exposed inner crease.
            lo = exposed - painted + painted * j / m["face_rows"]
            hi = exposed - painted + painted * (j + 1) / m["face_rows"]
            if hi > 0:
                add(top + max(0, lo) * horizontal, top + hi * horizontal, stroke)
        for j, stroke in enumerate(atlas["tip"][i]):
            lo = j * thick / m["tip_rows"]
            hi = (j + 1) * thick / m["tip_rows"]
            add(lip + lo * vertical, lip + hi * vertical, stroke)
    image = Image.fromarray(np.clip(np.rint(buffer), 0, 255).astype("uint8"))
    if width != m["samples"]:
        image = image.resize((width, height), Image.Resampling.LANCZOS)
    return image
