"""Make the distributed cutouts from an extracted Zenodo 3254683 archive."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from primary_fits import read_image, write_image

# Active detector region, zero-based, half open. Overscan starts at x=2048.
X, Y, SIZE = 552, 1758, 64
GROUPS = {"bias": [1, 2, 3], "dark": [13, 14, 15], "flat": [14, 15, 16], "science": [37]}


def cut(source, dest, group, n):
    rel = ("darks/" if group in ("dark", "check_dark") else "") + f"ccd.{n:03d}.0.fits"
    path = source / rel
    data, h = read_image(path)
    tile = data[Y:Y+SIZE, X:X+SIZE]
    encoded = tile - 32768
    if not np.array_equal(encoded, encoded.astype(np.int16)):
        raise ValueError(f"cutout cannot be stored losslessly: {path}")
    meta = {k: h[k] for k in ("EXPTIME", "INSTRUME", "OBJECT", "IMAGETYP", "FILTER",
                               "DATE-OBS", "TELESCOP", "GAIN", "CCDBIN1", "CCDBIN2", "CHIPID")}
    meta.update(BZERO=32768, BSCALE=1, ORIGX0=X, ORIGY0=Y)
    name = f"{group}-{n:03d}.fits"
    write_image(dest / name, encoded, bitpix=16, metadata=meta)
    with path.open("rb") as stream:
        original = {"file": name, "archive_member": "example-cryo-LFC/" + rel,
                    "original_sha256": hashlib.file_digest(stream, "sha256").hexdigest()}
    return {"path": name, "exposure_s": h["EXPTIME"]}, original


def save(dest, manifest, sources):
    (dest / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    (dest / "sources.json").write_text(json.dumps(sources, indent=2) + "\n")


def crop(source, dest, holdouts=None):
    dest.mkdir(parents=True, exist_ok=False)
    manifest = {"saturation_adu": 50000}
    sources = []
    for group, numbers in GROUPS.items():
        manifest[group] = []
        for n in numbers:
            frame, original = cut(source, dest, group, n)
            manifest[group].append(frame)
            sources.append(original)
    save(dest, manifest, sources)
    if holdouts is not None:
        holdouts.mkdir(parents=True, exist_ok=False)
        for group in GROUPS:
            for frame in manifest[group]:
                frame["path"] = os.path.relpath(dest / frame["path"], holdouts)
        sources = []
        manifest["check_dark"] = []
        for n in (23, 17):
            frame, original = cut(source, holdouts, "check_dark", n)
            manifest["check_dark"].append(frame)
            sources.append(original)
        save(holdouts, manifest, sources)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("originals", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--holdouts", type=Path, help="additional directory for two unseen dark frames")
    args = parser.parse_args()
    crop(args.originals, args.destination, args.holdouts)
