"""Build calibration masters and reduce monochrome FITS observations."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import shutil
import tempfile
import warnings

import numpy as np
from primary_fits import read_image, write_image

BITS = {1: "static mask", 2: "no bias", 4: "no dark rate", 8: "no usable flat",
        16: "invalid or saturated science pixel", 32: "nonfinite calculation"}
OBS_KEYS = ("OBJECT", "FILTER", "INSTRUME", "TELESCOP", "DATE-OBS", "XBINNING", "YBINNING")
STAGES = ("bias", "dark", "flat", "science")


def number(value, name):
    if type(value) not in (float, int) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number")
    return value


def median_stack(images):
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="All-NaN slice encountered")
        return np.nanmedian(np.stack(images), axis=0)


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


class Observation:
    def __init__(self, manifest):
        self.root = manifest.parent
        self.config = json.loads(manifest.read_text())
        if not isinstance(self.config, dict):
            raise ValueError("manifest must be a JSON object")
        self.saturation = number(self.config.get("saturation_adu"), "saturation_adu")
        if self.saturation <= 0:
            raise ValueError("saturation_adu must be positive")
        self.min_flat = number(self.config.get("min_relative_flat", 0.01), "min_relative_flat")
        if not 0 <= self.min_flat < 1:
            raise ValueError("min_relative_flat must be in [0, 1)")
        self.bad = None
        self.shape = None
        self.settings = {}
        self.seen = set()
        self.report = {"manifest_sha256": sha256(manifest), "saturation_adu": self.saturation,
                       "frames": [], "products": [], "mask_bits": BITS, "min_relative_flat": self.min_flat}
        for group in STAGES:
            if not isinstance(self.config.get(group), list) or not self.config[group]:
                raise ValueError(f"{group} requires at least one frame")
        if "mask" in self.config:
            path = self.root / self.config["mask"]
            data, _ = read_image(path)
            self.shape = data.shape
            self.bad = (data != 0) | ~np.isfinite(data)
            self.report["static_mask"] = {"path": self.config["mask"], "sha256": sha256(path)}

    def frames(self, group):
        for item in self.config[group]:
            if not isinstance(item, dict) or not isinstance(item.get("path"), str):
                raise ValueError(f"{group} frame requires a path and exposure_s")
            path = self.root / item["path"]
            if path.resolve() in self.seen:
                raise ValueError(f"duplicate frame: {path}")
            self.seen.add(path.resolve())
            t = number(item.get("exposure_s"), f"{path} exposure_s")
            if t < 0 or (t == 0 and group != "bias"):
                raise ValueError(f"{group} exposure out of range: {t}")
            data, header = read_image(path)
            if self.shape is None:
                self.shape = data.shape
                self.bad = np.zeros(self.shape, dtype=bool)
            if self.shape != data.shape:
                raise ValueError(f"shape mismatch in {path}: {data.shape} != {self.shape}")
            if "EXPTIME" in header and not math.isclose(number(header["EXPTIME"], "EXPTIME"),
                                                        t, rel_tol=1e-7, abs_tol=1e-6):
                raise ValueError(f"EXPTIME mismatch in {path}")
            keys = ["INSTRUME", "DETECTOR", "CHIPID", "GAIN", "XBINNING", "YBINNING",
                    "CCDBIN1", "CCDBIN2"]
            if group in ("flat", "science"):
                keys.append("FILTER")
            for key in keys:
                if key in header and self.settings.setdefault(key, header[key]) != header[key]:
                    raise ValueError(f"{key} mismatch in {path}")
            invalid = ~np.isfinite(data) | (data >= self.saturation)
            entry = {"group": group, "path": item["path"], "sha256": sha256(path),
                     "exposure_s": t, "unusable_raw": int(invalid.sum())}
            if group == "science":
                x, y = self.probe
                raw = data[y, x]
                entry["raw_probe_adu"] = float(raw) if np.isfinite(raw) else None
            self.report["frames"].append(entry)
            data[invalid | self.bad] = np.nan
            yield data, header, t, entry, invalid


def reduce(manifest, out, probe=None):
    obs = Observation(manifest)
    bias = median_stack([data for data, *_ in obs.frames("bias")])
    dark = median_stack([(data - bias) / t for data, _, t, _, _ in obs.frames("dark")])
    dark[~np.isfinite(dark)] = np.nan
    flats = []
    for data, _, t, entry, _ in obs.frames("flat"):
        corrected = data - bias - t * dark
        good = np.isfinite(corrected) & (corrected > 0)
        if not good.any():
            raise ValueError(f"flat has no positive unsaturated pixels: {entry['path']}")
        preliminary = float(np.median(corrected[good]))
        good &= corrected > preliminary * obs.min_flat
        norm = float(np.median(corrected[good]))
        entry["normalization_adu"] = norm
        entry["usable_for_normalization"] = int(good.sum())
        flats.append(np.where(good, corrected / norm, np.nan))
    flat = median_stack(flats)
    valid_flat = np.isfinite(flat) & (flat > 0)
    if not valid_flat.any():
        raise ValueError("master flat has no valid pixels")
    final_norm = float(np.median(flat[valid_flat]))
    flat[~valid_flat | (flat <= final_norm * obs.min_flat)] = np.nan
    flat /= final_norm
    if probe is None:
        probe = (obs.shape[1] // 2, obs.shape[0] // 2)
    x, y = probe
    if not (0 <= x < obs.shape[1] and 0 <= y < obs.shape[0]):
        raise ValueError("probe outside image (zero-based x y)")
    obs.probe = (x, y)
    obs.report.update(shape_yx=list(obs.shape), probe_xy=[x, y], final_flat_median=final_norm)
    write_image(out / "master-bias.fits", bias, metadata={"BUNIT": "adu"})
    write_image(out / "dark-rate.fits", dark, metadata={"BUNIT": "adu/s"})
    write_image(out / "normalized-flat.fits", flat, metadata={"BUNIT": "1"})
    for i, (data, header, t, entry, invalid) in enumerate(obs.frames("science"), start=1):
        prefix = f"science-{i:03d}"
        mask = (obs.bad.astype(np.uint8) | (~np.isfinite(bias)).astype(np.uint8)*2
                | (~np.isfinite(dark)).astype(np.uint8)*4 | (~np.isfinite(flat)).astype(np.uint8)*8
                | invalid.astype(np.uint8)*16)
        scaled_dark = t * dark
        calibrated = (data - bias - scaled_dark) / flat
        mask[(mask == 0) & ~np.isfinite(calibrated)] |= 32
        calibrated[mask != 0] = np.nan
        metadata = {key: header[key] for key in OBS_KEYS if key in header}
        metadata.update(EXPTIME=t, BUNIT="adu", CALSTAT="BDF")
        write_image(out / f"{prefix}-calibrated.fits", calibrated, metadata=metadata)
        write_image(out / f"{prefix}-mask.fits", mask, bitpix=8)
        write_image(out / f"{prefix}-dark-adu.fits", scaled_dark, metadata={"BUNIT": "adu"})
        values = dict(bias_adu=bias[y, x], dark_adu=scaled_dark[y, x],
                      flat=flat[y, x], calibrated_adu=calibrated[y, x])
        probe_values = {k: float(v) if np.isfinite(v) else None for k, v in values.items()}
        probe_values["raw_adu"] = entry["raw_probe_adu"]
        obs.report["products"].append(dict(source=entry["path"], prefix=prefix,
                                           valid=int((mask == 0).sum()), invalid=int((mask != 0).sum()),
                                           probe=probe_values, probe_mask=int(mask[y, x])))
    (out / "record.json").write_text(json.dumps(obs.report, indent=2, allow_nan=False) + "\n")


def publish(manifest, destination, probe=None):
    if destination.exists():
        raise ValueError(f"output already exists: {destination}")
    destination.parent.mkdir(exist_ok=True, parents=True)
    stage = Path(tempfile.mkdtemp(prefix=".ccd-stage-", dir=destination.parent))
    try:
        reduce(manifest, stage, probe)
        stage.rename(destination)
    finally:
        if stage.exists():
            shutil.rmtree(stage)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("destination", type=Path, help="new directory for FITS and record.json")
    parser.add_argument("--pixel", type=int, nargs=2, metavar=("X", "Y"), help="zero-based detector pixel")
    args = parser.parse_args()
    try:
        publish(args.manifest, args.destination, args.pixel)
    except (ValueError, OSError, TypeError, OverflowError) as error:
        parser.exit(2, f"calibration failed: {error}\n")
    report = json.loads((args.destination / "record.json").read_text())
    for item in report["products"]:
        print(f"{item['prefix']}: {item['valid']} valid, {item['invalid']} masked; "
              f"pixel {report['probe_xy']} = {item['probe']['calibrated_adu']} ADU")


if __name__ == "__main__":
    main()
