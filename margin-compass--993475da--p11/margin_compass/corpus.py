"""Original field notes, deterministic rendering, and group-disjoint evaluation."""
from functools import lru_cache
from pathlib import Path
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .estimate import features

SPLITS = {
    "train": (("DejaVuSans.ttf", "DejaVuSerif.ttf"), ("memo", "index"), 1031, 96),
    "holdout": (("LiberationSerif-Regular.ttf", "LiberationMono-Regular.ttf"),
                ("columns", "dispatch"), 73657, 40),
}
NOUNS = "beacon board cabinet case drawer hinge lamp ledger packet shelf table window".split()
VERBS = "checked cleaned counted dried folded marked measured placed repaired sealed sorted weighed".split()
COLORS = "amber blue brown copper cream green lilac olive rose silver slate white".split()


@lru_cache
def font_path(filename, root):
    candidates = sorted(Path(root).rglob(filename))
    if not candidates:
        raise ValueError(f"Missing training font {filename} under {root}")
    return str(candidates[0])


def line(rng):
    return f"{rng.choice(VERBS).capitalize()} the {rng.choice(COLORS)} {rng.choice(NOUNS)}."


def page(seed, filename, layout, font_root, angle):
    rng = random.Random(seed)
    width, height = rng.choice([580, 600, 640]), rng.choice([650, 680, 720])
    im = Image.new("L", (width, height), rng.randint(235, 255))
    draw = ImageDraw.Draw(im)
    path = font_path(filename, font_root)
    size = rng.randint(11, 17)
    body = ImageFont.truetype(path, size)
    heading = ImageFont.truetype(path, size + 8)
    x0, y = rng.randrange(30, 50), rng.randrange(26, 45)
    draw.text((x0, y), f"Field register  /  {seed}", font=heading, fill=30)
    y += 50
    columns = [x0, width // 2 + 5] if layout == "columns" else [x0]
    for x in columns:
        by = y + (rng.randrange(6) if layout == "columns" else 0)
        for row in range(rng.randint(12, 19)):
            if layout == "index":
                text = f"{rng.randrange(10,99)}     {line(rng)}"
            elif layout == "dispatch" and row % 4 == 0:
                text = f"Station {rng.randrange(1, 15)} / shift {rng.randrange(1, 5)}"
                by += size // 2
            elif layout == "memo":
                text = line(rng) + " " + line(rng)
            else:
                text = line(rng)
            draw.text((x, by), text, font=body, fill=rng.randrange(15, 85))
            by += size + rng.randint(5, 10)
            if by > height - 32:
                break
    rotated = im.rotate(angle, Image.Resampling.BICUBIC, fillcolor=247)
    grain = np.random.default_rng(seed).normal(0, rng.uniform(0.8, 4), (height, width))
    shade = np.linspace(-rng.uniform(0, 25), 0, width)
    return Image.fromarray(np.clip(np.asarray(rotated) + grain + shade, 0, 255).astype("uint8"))


def corpus(split, font_root):
    fonts, layouts, start, count = SPLITS[split]
    for index in range(count):
        seed = start + index
        angle = round(random.Random(seed * 71).uniform(-5.8, 5.8), 3)
        font, layout = fonts[index % len(fonts)], layouts[(index // len(fonts)) % len(layouts)]
        im = page(seed, font, layout, font_root, angle)
        vector, stats, reasons = features(im)
        yield {"seed": seed, "font": font, "layout": layout, "truth_deg": angle,
               "features": vector, "reasons": reasons, "diagnostics": stats}
