"""Feasibility probe: check the tile boundary with an independent JPEG metadata reader."""
import json
import subprocess
from pathlib import Path
from urllib.parse import unquote, urlsplit

base = Path(__file__).resolve().parents[1] / "examples"
for reference, expected in [
    ("atlases/Field%20Notes.jpg#xywh=120,60,120,60", True),
    ("atlases/Field%20Notes.jpg#xywh=121,60,120,60", False),
]:
    parts = urlsplit(reference)
    path = base / unquote(parts.path)
    result = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "json", path])
    stream = json.loads(result)["streams"][0]
    w, h = stream["width"], stream["height"]
    x, y, tw, th = map(int, parts.fragment.removeprefix("xywh=").split(","))
    fits = x + tw <= w and y + th <= h
    assert fits == expected
    print(reference, f"image={w}x{h}", f"right={x+tw}", f"bottom={y+th}", f"fits={fits}")
