"""Rebuild three linear scans and the provenance ledger from the Gold 200 release ZIP."""
import argparse
import hashlib
import io
import json
import zipfile
from pathlib import Path

import numpy as np
import rawpy
import tifffile

ZIP_SHA256 = "07b2ab7e81cb2e4397cde501cff4ec18652a67210829a24fa149d40e5b773684"
PREFIX = "gold200-dataset-2026-10-14/film-scans/"
# (LED colour, matching CFA filter, denominator of common reference shutter).
LEDS = (("red", b"R", 350), ("green", b"G", 90), ("blue", b"B", 200))
FRAMES = (13, 17, 18)
ANCHOR = (110, 2, 30, 4)
CHECK = (5, 260, 8, 24)
CROP = (35, 18, 805, 536)
SAMPLES = {
    "base_a": {"frame": "01", "rect": [5, 120, 8, 30]},
    "base_b": {"frame": "01", "rect": [865, 125, 6, 24]},
    "neutral": {"frame": "01", "rect": [113, 141, 36, 23]},
}


def median_patch(image, box):
    x, y, w, h = box
    return np.median(image[y:y+h, x:x+w], axis=(0, 1))


def load_led(archive, frame, colour, label, rate):
    start = f"{PREFIX}frame{frame}/frame{frame}-{colour}-"
    matches = [s for s in archive.namelist() if s.startswith(start) and s.endswith(".ARW")]
    if len(matches) != 1:
        raise ValueError(f"Expected one scan for {frame} {colour}, found {matches}")
    name, = matches
    blob = archive.read(name)
    with tifffile.TiffFile(io.BytesIO(blob)) as tif:
        tags = tif.pages[0].tags
        exif = tags["ExifTag"].value
        exposure = exif["ExposureTime"]
        iso = exif["ISOSpeedRatings"]
        if tags["Model"].value != "ILCE-7CM2" or tags["Orientation"].value != 1 or iso != 800:
            raise ValueError(f"Unexpected camera geometry or ISO for {name}")
    with rawpy.imread(io.BytesIO(blob)) as raw:
        s = raw.sizes
        if (s.flip, s.left_margin, s.top_margin, s.crop_left_margin, s.crop_top_margin,
                s.crop_width, s.crop_height) != (0, 0, 0, 12, 8, 7008, 4672):
            raise ValueError(f"Unexpected active area or rotation for {name}")
        if raw.raw_pattern.tolist() != [[0, 1], [3, 2]] or raw.color_desc != b"RGBG":
            raise ValueError(f"Unexpected Bayer pattern for {name}")
        if raw.white_level != 16383 or list(raw.black_level_per_channel) != [512] * 4:
            raise ValueError(f"Unexpected sensor levels for {name}")
        if list(raw.camera_white_level_per_channel) != [15360] * 4:
            raise ValueError(f"Unexpected camera-reported white levels for {name}")
        window = raw.raw_image_visible[8:4680, 12:7020]
        total = np.zeros((584, 876), np.float64)
        count = at_ceiling = crop_ceiling = 0
        for dy, dx in np.ndindex(2, 2):
            pos = raw.raw_pattern[dy, dx]
            if raw.color_desc[pos:pos+1] != label:
                continue
            sites = window[dy::2, dx::2]
            at_ceiling += int(np.count_nonzero(sites >= raw.white_level))
            x, y, w, h = CROP
            crop_sites = sites[4*y:4*(y+h), 4*x:4*(x+w)]
            crop_ceiling += int(np.count_nonzero(crop_sites >= raw.white_level))
            # Sixteen photosites at this CFA offset per 8x8 output footprint.
            total += sites.reshape(584, 4, 876, 4).sum(axis=(1, 3)) / 16 - raw.black_level_per_channel[pos]
            count += 1
        denom = raw.white_level - raw.black_level_per_channel[0]
        plane = np.maximum(0, total / count) / denom
    num, den = exposure
    plane *= den / (num * rate)
    return plane, {
        "member": name, "bytes": len(blob), "sha256": hashlib.sha256(blob).hexdigest(),
        "camera": "Sony ILCE-7CM2", "iso": iso, "orientation": 1,
        "shutter_seconds": [num, den], "matching_cfa_offsets": count,
        "per_channel_black": 512, "raw_white": 16383, "camera_white": 15360,
        "sites_at_raw_white_in_full_window": at_ceiling,
        "sites_at_raw_white_in_workflow_crop": crop_ceiling,
    }


def digest(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def write_json(path, obj):
    path.write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def build(source, dest):
    if digest(source) != ZIP_SHA256:
        raise ValueError("File digest differs from the published test archive")
    if dest.exists():
        raise ValueError(f"Output must be a new directory: {dest}")
    dirs = dest / "linear"
    dirs.mkdir(parents=True)
    frames, ledger = [], []
    reference = None
    with zipfile.ZipFile(source) as archive:
        for frame in FRAMES:
            channels = [load_led(archive, frame, *spec) for spec in LEDS]
            before = np.stack([p for p, _ in channels], axis=2)
            anchor = median_patch(before, ANCHOR)
            if reference is None:
                reference = anchor.copy()
            scale = reference / anchor
            aligned = before * scale
            if aligned.min() < 0 or aligned.max() >= 1:
                raise ValueError(f"Frame {frame}: output needs more numeric headroom")
            u16 = np.rint(aligned * 65535).astype("<u2")
            file = dirs / f"{frame}.tif"
            wording = f"Linear transmission, Sony ILCE-7CM2 CFA / RM120 narrowband LEDs; frame {frame}; see SOURCE.md"
            tifffile.imwrite(file, u16, photometric="rgb", compression="deflate", metadata=None,
                             description=wording, software="Roll Base R1")
            frames.append(dict(file=f"linear/{frame}.tif", sha256=digest(file),
                               crop=list(CROP), check=list(CHECK), film_frame=frame))
            ledger.append({
                "film_frame": frame, "sources_rgb": [d for _, d in channels],
                "anchor_after_exif_before_edge_equalization": anchor.tolist(),
                "applied_edge_gains_rgb": scale.tolist(),
                "independent_check_before_edge_equalization": median_patch(before, CHECK).tolist(),
                "independent_check_after_edge_equalization": median_patch(aligned, CHECK).tolist(),
                "uint16_pixels_sha256_little_endian_rgb": hashlib.sha256(u16.tobytes()).hexdigest(),
                "uint16_min_rgb": u16.min(axis=(0, 1)).tolist(), "uint16_max_rgb": u16.max(axis=(0, 1)).tolist(),
            })
    write_json(dest / "workflow.json", {"frames": frames, "samples": SAMPLES})
    write_json(dest / "raw-manifest.json", {"source_archive_sha256": ZIP_SHA256,
               "orientation": "as captured", "exposure_reference_denominators_rgb": [350, 90, 200],
               "exposure_anchor_xywh": ANCHOR, "independent_check_xywh": CHECK,
               "sensor_window_xywh": [12, 8, 7008, 4672], "bin_size": 8, "frames": ledger})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zip", type=Path)
    parser.add_argument("new_output", type=Path)
    args = parser.parse_args()
    build(args.zip, args.new_output)
