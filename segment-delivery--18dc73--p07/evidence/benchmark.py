"""Median pixel-sweep time only; compare on the same machine with the same interpreter."""
from hashlib import sha256
from pathlib import Path
import json
import random
import statistics
import sys
import time
from PIL import Image

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from audit import measure

def benchmark(label, image):
    image.load()
    seconds = []
    for _ in range(5):
        begin = time.perf_counter()
        result = measure(image)
        seconds.append(time.perf_counter() - begin)
    rows = [(i, r.area, r.bbox(), r.first_x, r.top) for i, r in sorted(result.items())]
    checksum = sha256(json.dumps(rows).encode()).hexdigest()[:16]
    print(f"{label} size={image.width}x{image.height} segments={len(result)} "
          f"median_s={statistics.median(seconds):.6f} geometry_sha256_prefix={checksum}")

for path in sorted((root / "examples/official/masks").glob("*.png")):
    with Image.open(path) as image:
        benchmark(path.stem, image)
rng = random.Random(7)
image = Image.new("RGB", (320, 180))
image.putdata([(rng.randrange(8), 0, 0) for _ in range(image.width * image.height)])
benchmark("synthetic_high_boundary", image)
