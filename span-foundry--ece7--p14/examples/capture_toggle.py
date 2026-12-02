"""Capture invalidated scanline runs from two actual Pillow renderings of an original toggle."""
import itertools
import json
from pathlib import Path
import sys
from PIL import Image, ImageDraw

OUT = Path(__file__).parent
sys.path.insert(0, str(OUT.parent))
from span_foundry import evaluate


def frame(checked):
    image = Image.new("RGB", (48, 24), "#17272f")
    draw = ImageDraw.Draw(image)
    fill = "#117766" if checked else "#435361"
    draw.rounded_rectangle((2, 2, 45, 21), radius=9, fill=fill)
    left = 26 if checked else 5
    draw.ellipse((left, 4, left + 15, 19), fill="#fbf8e9")
    return image


def capture():
    before, after = frame(False), frame(True)
    rects = []
    pixels = set()
    for y in range(before.height):
        changed = [x for x in range(before.width) if before.getpixel((x, y)) != after.getpixel((x, y))]
        pixels.update((x, y) for x in changed)
        for _, group in itertools.groupby(enumerate(changed), key=lambda item: item[1] - item[0]):
            run = [x for _, x in group]
            rects.append([run[0], y, run[-1] + 1, y + 1])
    perimeter = sum((x + dx, y + dy) not in pixels for x, y in pixels
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
    document = {"rects": rects}
    result = evaluate(document)
    assert (result["area"], result["perimeter"]) == (len(pixels), perimeter)
    for name, data in (("toggle.json", document), ("toggle.result.json", result)):
        (OUT / name).write_text(json.dumps(data, separators=(",", ":")) + "\n", encoding="utf-8")
    print(json.dumps({"renderer": "Pillow " + Image.__version__, "input_scanline_runs": len(rects),
                      "bands": len(result["bands"]), "changed_pixels": len(pixels), "exposed_edges": perimeter}))


if __name__ == "__main__":
    capture()
