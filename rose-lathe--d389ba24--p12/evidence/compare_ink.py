"""Inspect the three preselected regions of the 720 x 480 Two Tides edition."""
import sys

import numpy as np
from PIL import Image


def measure(path):
    with Image.open(path) as image:
        if image.size != (720, 480):
            raise ValueError("expected a 720 x 480 Two Tides plate")
        pixels = np.asarray(image.convert("RGB"), dtype=float)
    regions = {"overlap": (76, 42, 104, 77), "left": (41, 41, 81, 80), "right": (99, 40, 139, 80)}
    for name, box in regions.items():
        x0, y0, x1, y1 = (v * 4 for v in box)
        distances = np.linalg.norm(pixels[y0:y1, x0:x1] - [246, 238, 224], axis=2)
        print(f"{name}: {(distances <= 24).mean():.2%} open, {(distances > 100).mean():.2%} dark")


if __name__ == "__main__":
    for filename in sys.argv[1:]:
        print(filename)
        measure(filename)
