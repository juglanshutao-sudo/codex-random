#!/usr/bin/env python3
"""Independent numerical audit of three linear Gold 200 scans. No Roll Base imports."""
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
FRAMES = (13, 17, 18)
COLORS = (("red", "R", 350), ("green", "G", 90), ("blue", "B", 200))


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def rectangle(image, rect):
    x, y, width, height = rect
    return image[y:y + height, x:x + width]


def median(image, rect):
    return np.median(rectangle(image, rect), axis=(0, 1))


def raw_channel(archive, member, channel, reference_denominator, crop):
    encoded = archive.read(member)
    with tifffile.TiffFile(io.BytesIO(encoded)) as tif:
        exposure = tif.pages[0].tags["ExifTag"].value["ExposureTime"]
    with rawpy.imread(io.BytesIO(encoded)) as raw:
        # Source RGB reconstruction has four CFA offsets: R, G, G, B.
        labels = raw.color_desc.decode()
        select = np.array([[labels[c] == channel for c in line] for line in raw.raw_pattern])
        positions = np.argwhere(select)
        window = raw.raw_image_visible[8:4680, 12:7020]
        if window.shape != (4672, 7008) or not len(positions):
            raise ValueError(f"{member}: unsupported sensor window or CFA")
        response = np.zeros((584, 876), dtype=np.float64)
        maximum = count_camera_white = count_raw_white = 0
        x, y, w, h = crop
        for dy, dx in positions:
            cfa_index = raw.raw_pattern[dy, dx]
            sites = window[dy::2, dx::2]
            image_sites = sites[4 * y:4 * (y + h), 4 * x:4 * (x + w)]
            maximum = max(maximum, int(image_sites.max()))
            count_raw_white += int(np.sum(image_sites >= raw.white_level))
            count_camera_white += int(np.sum(
                image_sites >= raw.camera_white_level_per_channel[cfa_index]
            ))
            black = raw.black_level_per_channel[cfa_index]
            # The selected offsets in one output pixel contain sixteen sites apiece.
            grouped = sites.reshape(584, 4, 876, 4).mean(axis=(1, 3))
            response += (grouped - black) / (raw.white_level - black)
        response /= len(positions)
    numerator, denominator = exposure
    response *= denominator / (numerator * reference_denominator)
    np.maximum(response, 0.0, out=response)
    return response, dict(member=member, sha256=hashlib.sha256(encoded).hexdigest(),
                          exposure=list(exposure), crop_max=maximum,
                          sites_at_camera_white_in_crop=count_camera_white,
                          sites_at_raw_white_in_crop=count_raw_white)


def flag_summary(scan, rect, base, gain, span):
    x0, y0, _, _ = rect
    crop = rectangle(scan, rect)
    mapped = -np.log10(np.maximum(crop, 1) / base) * gain / span
    linear = np.clip(mapped, 0, 1)
    encoded = np.rint(np.where(linear <= 0.0031308, 12.92 * linear,
                               1.055 * linear ** (1 / 2.4) - 0.055) * 65535)
    flags = {"sensor_dark": crop <= 1, "sensor_light": crop >= 65534,
             "above_base": crop > 1.04 * base, "output_white": mapped > 1,
             "output_black": encoded == 0}
    counts, first = {}, {}
    for kind, flag in flags.items():
        counts[kind] = flag.sum(axis=(0, 1)).tolist()
        for ci, label in enumerate("RGB"):
            hits = np.flatnonzero(flag[:, :, ci])
            if len(hits):
                y, x = np.unravel_index(hits[0], flag.shape[:2])
                first[kind + ":" + label] = [int(x0 + x), int(y0 + y), int(crop[y, x, ci])]
    return counts, first


def audit(archive_path, workflow_path, span):
    digest = file_hash(archive_path)
    if digest != ZIP_SHA256:
        raise ValueError("ZIP digest differs from the public v1.0 release asset")
    layout = json.loads(workflow_path.read_text(encoding="utf8"))
    if tuple(row["film_frame"] for row in layout["frames"]) != FRAMES:
        raise ValueError("Expected the three source frames 13, 17 and 18 in order")
    scans = []
    tiff_hashes = []
    for row in layout["frames"]:
        path = workflow_path.parent / row["file"]
        tiff_hashes.append(file_hash(path))
        if tiff_hashes[-1] != row["sha256"]:
            raise ValueError(f"{path}: SHA-256 mismatch")
        scan = tifffile.imread(path)
        if scan.shape != (584, 876, 3) or scan.dtype != np.uint16:
            raise ValueError(f"{path}: unexpected layout")
        scans.append(scan)
    samples = {}
    for name, spec in layout["samples"].items():
        pixels = rectangle(scans[int(spec["frame"]) - 1], spec["rect"]).reshape(-1, 3)
        valid = pixels[((pixels > 1) & (pixels < 65534)).all(axis=1)]
        samples[name] = np.median(valid, axis=0)
    base = (samples["base_a"] + samples["base_b"]) / 2
    delta = abs(np.log10(samples["base_a"] / samples["base_b"]))
    neutral = -np.log10(samples["neutral"] / base)
    gain = np.median(neutral) / neutral
    records = []
    with zipfile.ZipFile(archive_path) as archive:
        members = archive.namelist()
        for i, (row, scan) in enumerate(zip(layout["frames"], scans, strict=True)):
            frame = row["film_frame"]
            channels, originals = [], []
            for color, code, denominator in COLORS:
                suffix = f"/film-scans/frame{frame}/frame{frame}-{color}-"
                matches = [m for m in members if suffix in m and m.endswith(".ARW")]
                if len(matches) != 1:
                    raise ValueError(f"Expected one raw {color} exposure of frame {frame}")
                plane, source = raw_channel(archive, matches[0], code, denominator, row["crop"])
                channels.append(plane)
                originals.append(source)
            image = np.stack(channels, axis=-1)
            edge = median(image, (110, 2, 30, 4))
            if i == 0:
                base_edge = edge
            factor = base_edge / edge
            recovered = np.rint(image * factor * 65535).astype("uint16")
            mismatches = int(np.count_nonzero(recovered != scan))
            if mismatches:
                raise ValueError(f"Frame {frame}: {mismatches} unequal RGB channel elements")
            counts, first = flag_summary(scan, row["crop"], base, gain, span)
            records.append(dict(film_frame=frame, tiff_sha256=tiff_hashes[i], sources=originals,
                                equal_rgb_elements=int(scan.size), exposure_border_xywh=[110,2,30,4],
                                edge_gains_rgb=factor.tolist(),
                                check_delta_od=np.log10(median(scan, row["check"]) / base).tolist(),
                                counts=counts, first_source_xy_tiff_code=first))
    return dict(zip_sha256=digest, density_span=span, sample_medians_u16={
        k: v.tolist() for k, v in samples.items()
    }, base_delta_od=delta.tolist(), base_u16=base.tolist(), neutral_proxy_od=neutral.tolist(),
                channel_gains=gain.tolist(), frames=records)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zip", type=Path, help="Existing Gold 200 v1.0 ZIP (read in place)")
    parser.add_argument("workflow", type=Path, help="Path to gold200/workflow.json beside linear/")
    parser.add_argument("--span", type=float, default=1.4, help="Common density span used to compute flags")
    args = parser.parse_args()
    if not np.isfinite(args.span) or args.span <= 0:
        parser.error("Density span must be positive and finite")
    result = audit(args.zip, args.workflow, args.span)
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
