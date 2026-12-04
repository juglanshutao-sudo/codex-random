"""Original deterministic simulated scans and a scalar RGB16 oracle for P05 review."""
import csv
import hashlib
import json
import math
import statistics
from pathlib import Path

import numpy as np
import tifffile


BASE = (48900, 39200, 30400)
NEUTRAL_DENSITY = (.42, .48, .39)
CROP = (8, 9, 34, 20)
SAMPLES = [
    ("01", "--base-a", 7, 1, 5, 4, "--neutral", 31, 20, 6, 6),
    ("02", "--base-b", 32, 1, 6, 4),
]


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")


def fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inventory(folder):
    return {p.name: fingerprint(p) for p in sorted(folder.iterdir()) if p.is_file()}


def generate(folder):
    folder.mkdir()
    yy, xx = np.indices((37, 53))
    for index in range(4):
        density = .18 + .25 * (xx / 52) ** 2 + .09 * np.cos((yy + index * 5) * .2) + .014 * index
        transmission = np.array(BASE) * 10 ** (-density[:, :, None] * np.array([1., 1.05, .94]))
        image = np.rint(transmission).astype("uint16")
        image[:6] = BASE
        image[20:26, 31:37] = np.rint(np.array(BASE) * 10 ** -np.array(NEUTRAL_DENSITY))
        if index == 2:
            image[13, 22, 2] = 0
            image[25, 32, 2] = 1
            image[4, 3, 2] = 1  # Outside the selected crop.
            image[17, 35, 1] = 65535
        tifffile.imwrite(folder / f"strip {index + 5}.tif", image, photometric="rgb",
                         metadata=None, description="Independent simulated film frame; linear RGB16.")


def verify_scalar(raw, proof):
    neutral_codes = [round(b * 10 ** -d) for b, d in zip(BASE, NEUTRAL_DENSITY)]
    neutral = [-math.log10(n / b) for n, b in zip(neutral_codes, BASE)]
    gains = [statistics.median(neutral) / n for n in neutral]
    x0, y0, width, height = CROP
    total = 0
    maximum = 0
    for frame in range(1, 5):
        source = tifffile.imread(raw / f"strip {frame + 4}.tif")
        positive = tifffile.imread(proof / f"positive-{frame:02}.tif")
        if positive.shape != (height, width, 3) or positive.dtype != np.uint16:
            raise ValueError(f"Frame {frame} was not exported as the expected RGB16 crop")
        for row in range(height):
            for col in range(width):
                for band in range(3):
                    raw_code = int(source[row + y0, col + x0, band])
                    density = -math.log10(max(raw_code, 1) / BASE[band])
                    linear = min(1, max(0, density * gains[band] / 1.4))
                    encoded = (12.92 * linear if linear <= .0031308
                               else 1.055 * linear ** (1 / 2.4) - .055)
                    error = abs(round(65535 * encoded) - int(positive[row, col, band]))
                    maximum = max(maximum, error)
                    total += 1
    if maximum or total != 8160:
        raise ValueError(f"Scalar comparison: {total} codes, max {maximum} LSB")
    return {"checked_codes": total, "max_lsb": maximum}


def verify_coordinates(proof):
    with (proof / "locations.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    keys = {("sensor_dark", "B"): (2, 22, 13), ("sensor_light", "G"): (1, 35, 17)}
    results = {}
    for (flag, channel), expected in keys.items():
        matches = [row for row in rows if
                   (row["frame"], row["flag"], row["channel"]) == ("03", flag, channel)]
        if len(matches) != 1:
            raise ValueError(f"Expected one location row for 03/{flag}/{channel}")
        actual = tuple(int(matches[0][name]) for name in ("pixels", "first_source_x", "first_source_y"))
        if actual != expected:
            raise ValueError(f"{flag}/{channel}: {actual} != {expected}")
        results[f"{flag}/{channel}"] = actual
    mask = tifffile.imread(proof / "flags-03.tif")
    bits = read_json(proof / "report.json")["flag_bits"]
    expected_mask = {"sensor_dark": (2, {(4, 14), (16, 24)}), "sensor_light": (1, {(8, 27)})}
    for flag, (band, locations) in expected_mask.items():
        marked = set(map(tuple, np.argwhere(mask[:, :, band] & bits[flag])))
        if marked != locations:
            raise ValueError(f"Mask disagrees with cropped raw coordinates for {flag}: {marked}")
    return results


def damage_deflate(path):
    image = tifffile.imread(path)
    tifffile.imwrite(path, image, photometric="rgb", compression="deflate", metadata=None)
    with tifffile.TiffFile(path) as source:
        offset = source.pages[0].dataoffsets[0]
    with path.open("r+b") as handle:
        handle.seek(offset)
        handle.write(b"\x00\x00")
    with tifffile.TiffFile(path) as source:
        if source.pages[0].imagewidth != 53:
            raise ValueError("Fixture should retain a valid TIFF directory")
        try:
            source.asarray()
        except Exception as exc:
            return f"{type(exc).__module__}.{type(exc).__name__}"
    raise ValueError("Damaged compression stream unexpectedly decoded")
