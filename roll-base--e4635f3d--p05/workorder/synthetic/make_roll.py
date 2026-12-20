"""Generate five independently simulated, linear RGB16 film scans. CC0-1.0."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import tifffile


WIDTH, HEIGHT = 128, 92
BASE = np.array([49800.0, 34300.0, 23200.0])
DYE = np.array([0.90, 1.00, 1.12])
CROP = [10, 12, 108, 68]
LEFT = [12, 3, 25, 6]
RIGHT = [88, 3, 25, 6]
NEUTRAL = [18, 64, 14, 10]
NAMES = ["quay", "haze", "gangway", "lantern", "ebb"]


def pier_scene(frame, x, y):
    """Three notional dye densities for a harbour seen from a moving quay."""
    # Each frame has a different horizon and relative boat / lamp positions.
    horizon = 43 + (frame % 3) + 1.8 * np.sin(x / 18 + frame)
    density = 0.25 + 0.24 * (y / HEIGHT) + 0.04 * np.cos(x / 14)
    sea = y >= horizon
    ripples = 0.05 * np.cos(y * 1.3 + 0.08 * x + frame)
    density[sea] += 0.19 + ripples[sea]
    boat_x = 37 + 7 * frame
    boat_y = 54 + frame % 2
    deck = (y >= boat_y) & (y < boat_y + 5) & (abs(x - boat_x) < 17 - (y - boat_y))
    cabin = (abs(x - boat_x + 4) <= 5) & (y >= boat_y - 6) & (y < boat_y)
    mast = (abs(x - boat_x - 5) < 1.4) & (y >= boat_y - 15) & (y < boat_y)
    density[deck | cabin | mast] = 0.19
    pier_x = 96 - frame * 3
    pier = ((x >= pier_x) & (y >= 62) & (y < 65)) | (
        (x >= pier_x) & ((x - pier_x) % 11 < 2) & (y >= 65))
    density[pier] = 0.14
    arr = density[..., None] * DYE
    arr[..., 0] += np.where(sea, 0.02, 0.07)
    arr[..., 2] += np.where(sea, 0.08, 0.02)
    return arr


def scan(frame):
    y, x = np.indices((HEIGHT, WIDTH))
    inner = (x >= 8) & (x < 120) & (y >= 11) & (y < 82)
    density = np.where(inner[..., None], pier_scene(frame, x, y), 0.0)
    # A matte grey square of constant density sits on each frame.
    density[63:75, 17:33] = 0.43 * DYE
    if frame == 2:
        # A high-density patch of the image should be recovered with a wider span.
        density[29:39, 57:72] = 1.62 * DYE
    if frame == 5:
        # Local stain of the upper-left film edge; the opposite edge stays clean.
        density[2:10, 10:39, 1] = 0.12
    lamp = 1 + 0.001 * (x - 64) / 64 + 0.001 * (y - 46) / 46
    # Small deterministic readout dither, no random seed or RGB tone curve.
    c = np.arange(3)
    dither = ((17 * x[..., None] + 11 * y[..., None] + 13 * frame + 7 * c) % 17 - 8) / 5
    counts = BASE * lamp[..., None] * 10 ** (-density) + dither
    rgb = np.rint(counts).clip(2, 65533).astype(np.uint16)
    if frame == 3:
        # Simulated channel saturation in a 9×6 rectangle, in original coordinates.
        rgb[47:53, 73:82, 1] = 65535
    return rgb


def generate(dest):
    dest.mkdir(parents=True, exist_ok=False)
    sources = dest / "scans"
    sources.mkdir()
    records = []
    for index, name in enumerate(NAMES, 1):
        rgb = scan(index)
        filename = sources / f"{index:02d}-{name}.tif"
        tifffile.imwrite(filename, rgb, byteorder="<", photometric="rgb",
                         compression=None, metadata=None, software=False, datetime=False)
        with tifffile.TiffFile(filename) as tiff:
            assert len(tiff.pages) == 1
            page = tiff.pages[0]
            assert page.samplesperpixel == 3 and page.bitspersample == 16
            decoded = page.asarray()
        np.testing.assert_array_equal(decoded, rgb)
        # TIFF hash is for these file bytes. Pixel hash remains useful across TIFF writers.
        records.append({"id": f"{index:02d}", "file": "scans/" + filename.name,
                        "file_sha256": hashlib.sha256(filename.read_bytes()).hexdigest(),
                        "pixel_sha256_le_rgb16": hashlib.sha256(decoded.astype("<u2").tobytes()).hexdigest()})
    manifest = {
        "source_kind": "independent synthetic; no physical film or camera RAW",
        "license": "CC0-1.0", "size": [WIDTH, HEIGHT], "frames": records,
        "coordinates": "top-left origin; [x,y,width,height] in source pixels",
        "crop": CROP, "reference_frame": "01", "base_a": LEFT, "base_b": RIGHT, "neutral": NEUTRAL,
        "truth": {"01": "healthy reference", "02": {"high_density": [57, 29, 15, 10], "relative_density_before_dye": 1.62},
                  "03": {"green_sensor_high": [73, 47, 9, 6], "count": 54, "first_source_xy": [73, 47], "first_crop_xy": [63, 35]},
                  "04": "healthy frame following the bypass candidate",
                  "05": {"stain_on_left_green": [10, 2, 29, 8], "clean_check_rect": RIGHT}},
        "generator": {"numpy": np.__version__, "tifffile": tifffile.__version__}
    }
    (dest / "inputs.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_directory", type=Path)
    args = parser.parse_args()
    m = generate(args.new_directory)
    print(f"Wrote {len(m['frames'])} synthetic linear scans and inputs.json to {args.new_directory}")
