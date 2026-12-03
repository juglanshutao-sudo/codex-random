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


def median_stack(images, group, quality):
    stacked = np.stack(images)
    contributors = np.isfinite(stacked).sum(axis=0)
    values, counts = np.unique(contributors, return_counts=True)
    quality["masters"][group] = {
        "frames": len(images),
        "pixels_by_contributor_count": {int(v): int(n) for v, n in zip(values, counts)},
        "single_contributor_pixels": int((contributors == 1).sum()),
    }
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="All-NaN slice encountered")
        return np.nanmedian(stacked, axis=0)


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
        self.digests = set()
        self.quality = {"masters": {}, "conditions": {}, "science": []}
        self.report = {"manifest_sha256": sha256(manifest), "saturation_adu": self.saturation,
                       "frames": [], "products": [], "mask_bits": BITS, "min_relative_flat": self.min_flat}
        for group in STAGES:
            if not isinstance(self.config.get(group), list) or not self.config[group]:
                raise ValueError(f"{group} requires at least one frame")
        if "check_dark" in self.config and (not isinstance(self.config["check_dark"], list)
                                            or not self.config["check_dark"]):
            raise ValueError("check_dark must be a nonempty frame list")
        if "mask" in self.config:
            path = self.root / self.config["mask"]
            data, _ = read_image(path)
            self.shape = data.shape
            self.bad = (data != 0) | ~np.isfinite(data)
            self.report["static_mask"] = {"path": self.config["mask"], "sha256": sha256(path)}

    def frames(self, group):
        conditions = {"frames": len(self.config[group]), "dates": set(), "missing_date": 0,
                      "ccd_temperature_c": [], "missing_ccd_temperature": 0}
        self.quality["conditions"][group] = conditions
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
            date = str(header.get("DATE-OBS", "")).strip()
            if date:
                conditions["dates"].add(date[:10])
            else:
                conditions["missing_date"] += 1
            temp = header.get("CCD-TEMP")
            if type(temp) in (int, float) and math.isfinite(temp):
                conditions["ccd_temperature_c"].append(temp)
            else:
                conditions["missing_ccd_temperature"] += 1
            invalid = ~np.isfinite(data) | (data >= self.saturation)
            digest = sha256(path)
            if group == "check_dark" and digest in self.digests:
                raise ValueError(f"holdout repeats an input file: {path}")
            self.digests.add(digest)
            entry = {"group": group, "path": item["path"], "sha256": digest,
                     "exposure_s": t, "unusable_raw": int(invalid.sum())}
            if group == "science":
                x, y = self.probe
                raw = data[y, x]
                entry["raw_probe_adu"] = float(raw) if np.isfinite(raw) else None
            self.report["frames"].append(entry)
            data[invalid | self.bad] = np.nan
            yield data, header, t, entry, invalid


        conditions["dates"] = sorted(conditions["dates"])
        temps = conditions.pop("ccd_temperature_c")
        conditions["ccd_temperature_c_range"] = [min(temps), max(temps)] if temps else None


def residual_statistics(values):
    center = np.median(values)
    return {"median_adu": float(center), "median_absolute_error_adu": float(np.median(abs(values))),
            "mad_about_median_adu": float(np.median(abs(values - center))),
            "p95_absolute_error_adu": float(np.percentile(abs(values), 95))}


def check_dark_model(obs, bias, rate, out):
    results = []
    for i, (data, _, t, entry, _) in enumerate(obs.frames("check_dark"), start=1):
        after_bias = data - bias
        residual = after_bias - t * rate
        valid = np.isfinite(residual) & np.isfinite(after_bias)
        if not valid.any():
            raise ValueError(f"holdout has no usable pixels: {entry['path']}")
        residual[~valid] = np.nan
        filename = f"check-dark-{i:03d}-residual.fits"
        write_image(out / filename, residual, metadata={"BUNIT": "adu", "EXPTIME": t})
        results.append({"source": entry["path"], "sha256": entry["sha256"], "exposure_s": t,
                        "residual_fits": filename, "valid": int(valid.sum()),
                        "invalid": int((~valid).sum()), "bias_only": residual_statistics(after_bias[valid]),
                        "bias_and_scaled_dark": residual_statistics(residual[valid])})
    (out / "dark-validation.json").write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")


def reduce(manifest, out, probe=None):
    obs = Observation(manifest)
    bias = median_stack([data for data, *_ in obs.frames("bias")], "bias", obs.quality)
    dark = median_stack([(data - bias) / t for data, _, t, _, _ in obs.frames("dark")],
                        "dark", obs.quality)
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
    flat = median_stack(flats, "flat", obs.quality)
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
    dark_times = [entry["exposure_s"] for entry in obs.report["frames"] if entry["group"] == "dark"]
    low, high = min(dark_times), max(dark_times)
    obs.quality["dark_exposure_range_s"] = [low, high]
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
        obs.quality["science"].append({
            "prefix": prefix, "source": entry["path"], "exposure_s": t,
            "exposure_position": "below" if t < low else "above" if t > high else "within",
            "scale_to_nearest_dark_exposure": t / min(dark_times, key=lambda d: abs(d-t)),
            "mask_bit_pixel_counts": {bit: int(((mask & bit) != 0).sum()) for bit in BITS},
            "valid": int((mask == 0).sum()), "invalid": int((mask != 0).sum()),
        })
        values = dict(bias_adu=bias[y, x], dark_adu=scaled_dark[y, x],
                      flat=flat[y, x], calibrated_adu=calibrated[y, x])
        probe_values = {k: float(v) if np.isfinite(v) else None for k, v in values.items()}
        probe_values["raw_adu"] = entry["raw_probe_adu"]
        obs.report["products"].append(dict(source=entry["path"], prefix=prefix,
                                           valid=int((mask == 0).sum()), invalid=int((mask != 0).sum()),
                                           probe=probe_values, probe_mask=int(mask[y, x])))
    if "check_dark" in obs.config:
        check_dark_model(obs, bias, dark, out)
    (out / "quality.json").write_text(json.dumps(obs.quality, indent=2, allow_nan=False) + "\n")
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
