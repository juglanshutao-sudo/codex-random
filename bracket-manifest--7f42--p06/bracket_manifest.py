#!/usr/bin/env python3
"""Audit a directory of JPEG/TIFF exposures before an HDR panorama merge."""
from __future__ import annotations
import argparse
import json
import math
import os
import re
import sys
import tempfile
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from PIL import Image

SUPPORTED = {".jpg", ".jpeg", ".tif", ".tiff"}
NS = 10**9
TAGS = {
    "camera_make": 271, "camera_model": 272, "serial": 42033,
    "captured": 36867, "subsecond": 37521, "utc_offset": 36881,
    "image_number": 37393, "bias_ev": 37380, "seconds": 33434,
    "f_number": 33437, "iso": 34855,
}


def readable(v):
    if isinstance(v, bytes):
        return v.decode("ascii", errors="replace").strip(" \x00")
    return str(v).strip(" \x00")


def finite(value):
    try:
        result = float(value)
        return result if math.isfinite(result) else None
    except (TypeError, ValueError, OverflowError, ZeroDivisionError):
        return None


@dataclass
class Frame:
    path: str
    raw: dict = field(default_factory=dict)
    camera: tuple | None = None
    start: int = 0
    resolution: int = NS
    number: int | None = None
    bias: float | None = None
    signal: float | None = None
    reason: str = ""


def timestamp(raw):
    date = datetime.strptime(raw["captured"], "%Y:%m:%d %H:%M:%S")
    tick = (date.toordinal() * 86400 + date.hour * 3600 + date.minute * 60 + date.second) * NS
    sub = raw.get("subsecond", "")
    if sub and not re.fullmatch(r"[0-9]{1,9}", sub):
        raise ValueError("subseconds")
    zone = raw.get("utc_offset")
    if zone is not None:
        m = re.fullmatch(r"([+-])([01][0-9]|2[0-3]):([0-5][0-9])", zone)
        if not m:
            raise ValueError("timezone")
        seconds = int(m[2]) * 3600 + int(m[3]) * 60
        tick -= (1 if m[1] == "+" else -1) * seconds * NS
    return tick + int(sub.ljust(9, "0")), 10 ** (9 - len(sub))


def read_frame(path, base, assumed):
    frame = Frame(path.relative_to(base).as_posix())
    try:
        with Image.open(path) as image:
            if image.format not in ("JPEG", "TIFF"):
                frame.reason = "unsupported_container"
                return frame
            outer = image.getexif()
            nested = outer.get_ifd(34665) if 34665 in outer else {}
            tags = {**dict(outer), **nested}
            frame.raw = {name: readable(tags[tag]) for name, tag in TAGS.items() if tag in tags}
            if image.format == "TIFF" and image.n_frames != 1:
                frame.reason = "multipage_tiff"
                return frame
    except (OSError, ValueError, TypeError, SyntaxError, IndexError, KeyError, OverflowError,
            Image.DecompressionBombError) as err:
        frame.reason = "unreadable"
        frame.raw["error"] = f"{type(err).__name__}: {err}"
        return frame

    raw = frame.raw
    if assumed:
        frame.camera = ("operator", assumed)
    elif raw.get("serial"):
        # Include maker because serial namespaces are manufacturer-specific.
        frame.camera = ("exif", raw.get("camera_make", ""), raw["serial"])
    else:
        frame.reason = "missing_camera_serial"
        return frame
    try:
        frame.start, frame.resolution = timestamp(raw)
    except (KeyError, ValueError):
        frame.reason = "invalid_or_missing_capture_time"
        return frame
    if raw.get("image_number", "").isascii() and raw.get("image_number", "").isdigit():
        frame.number = int(raw["image_number"])
    values = [finite(tags.get(TAGS[k])) for k in ("seconds", "iso", "f_number")]
    if all(x is not None and x > 0 for x in values):
        t, iso, aperture = values
        frame.signal = math.log2(t) + math.log2(iso) - 2 * math.log2(aperture)
    if "bias_ev" in raw:
        frame.bias = finite(tags[TAGS["bias_ev"]])
        if frame.bias is None:
            frame.reason = "invalid_bias"
    elif frame.signal is None:
        frame.reason = "missing_exposure_evidence"
    return frame


class Audit:
    def __init__(self, pattern, tolerance, max_gap):
        self.pattern = pattern
        self.tolerance = tolerance
        self.slot_centers = [Decimal(str(value)) for value in pattern]
        self.slot_radius = Decimal(str(tolerance))
        self.max_gap = max_gap
        self.records = []

    def record(self, frames, status, reasons, **detail):
        self.records.append({
            "id": len(self.records) + 1,
            "camera": list(frames[0].camera) if frames[0].camera else None,
            "status": status, "reasons": reasons, "paths": [f.path for f in frames], **detail,
        })

    def cross_check(self, frames):
        measured = [f for f in frames if f.signal is not None]
        if len(measured) < 2:
            return None
        anchor = measured[0]
        comparisons = []
        for frame in measured[1:]:
            tagged = frame.bias - anchor.bias
            observed = frame.signal - anchor.signal
            comparisons.append({
                "path": frame.path, "tag_delta_ev": round(tagged, 8),
                "settings_delta_ev": round(observed, 8),
                "agrees": abs(observed - tagged) <= self.tolerance + 1e-12,
            })
        return {"relative_to": anchor.path, "comparisons": comparisons}

    def explicit(self, frames):
        batch = []
        indexes = []

        def flush():
            if not batch:
                return
            missing = [v for i, v in enumerate(self.pattern) if i not in indexes]
            repeated = [v for i, v in enumerate(self.pattern) if indexes.count(i) > 1]
            reasons = (["missing_offsets"] if missing else []) + (["duplicate_offsets"] if repeated else [])
            comparison = self.cross_check(batch)
            if comparison and not all(c["agrees"] for c in comparison["comparisons"]):
                reasons.append("settings_disagree_with_bias")
            self.record(batch, "review" if reasons else "complete", reasons,
                        method="ExposureBiasValue", offsets_ev=[f.bias for f in batch],
                        missing_ev=missing, repeated_ev=repeated,
                        **({"settings_check": comparison} if comparison else {}))
            batch.clear()
            indexes.clear()

        for frame in frames:
            offset = Decimal(str(frame.bias))
            index = next((i for i, center in enumerate(self.slot_centers)
                          if abs(center - offset) <= self.slot_radius), None)
            if index is None:
                flush()
                self.record([frame], "review", ["unexpected_offset"], offsets_ev=[frame.bias])
                continue
            if indexes and index < indexes[-1]:
                flush()
            indexes.append(index)
            batch.append(frame)
        flush()

    def metered(self, frames):
        n = len(self.pattern)
        if len(frames) % n:
            self.record(frames, "review", ["metered_run_length"], method="settings",
                        expected_frames_per_group=n)
            return
        for i in range(0, len(frames), n):
            group = frames[i:i+n]
            deltas = [f.signal - group[0].signal for f in group]
            matches = all(abs(d - (ev - self.pattern[0])) <= self.tolerance + 1e-12
                          for d, ev in zip(deltas, self.pattern))
            self.record(group, "complete" if matches else "review", [] if matches else ["metered_pattern_mismatch"],
                        method="settings", relative_to_first_ev=[round(d, 8) for d in deltas])

    def process_ordered(self, frames):
        batch = []
        for f in frames:
            if batch and (f.reason or (f.bias is None) != (batch[-1].bias is None)
                          or f.start - batch[-1].start > self.max_gap * NS):
                (self.metered if batch[0].bias is None else self.explicit)(batch)
                batch = []
            if f.reason:
                self.record([f], "review", [f.reason])
            else:
                batch.append(f)
        if batch:
            (self.metered if batch[0].bias is None else self.explicit)(batch)

    def camera_run(self, frames):
        if any(f.reason == "invalid_or_missing_capture_time" for f in frames):
            self.record(frames, "review", ["camera_has_undated_frame"])
            return
        if len({"utc_offset" in f.raw for f in frames}) > 1:
            self.record(frames, "review", ["mixed_clock_basis"])
            return
        # Half-open intervals overlap when differing fractional precision obscures order.
        ordered = []
        cluster = []
        end = -1

        def consume():
            if len(cluster) == 1:
                ordered.extend(cluster)
            elif (len({(f.start, f.resolution) for f in cluster}) == 1
                  and all(f.number is not None for f in cluster)
                  and len({f.number for f in cluster}) == len(cluster)):
                ordered.extend(sorted(cluster, key=lambda f: f.number))
            else:
                self.process_ordered(ordered)
                ordered.clear()
                self.record(cluster, "review", ["ambiguous_capture_order"])

        for frame in sorted(frames, key=lambda f: (f.start, f.path)):
            if cluster and frame.start >= end:
                consume()
                cluster = []
            cluster.append(frame)
            end = max(end, frame.start + frame.resolution)
        if cluster:
            consume()
        self.process_ordered(ordered)

    def run(self, frames):
        cameras = defaultdict(list)
        for frame in frames:
            if frame.camera is None:
                self.record([frame], "review", [frame.reason])
            else:
                cameras[frame.camera].append(frame)
        for camera in sorted(cameras):
            self.camera_run(cameras[camera])
        return {
            "schema": "bracket-manifest/1",
            "settings": {"ordered_pattern_ev": self.pattern, "tolerance_ev": self.tolerance,
                         "max_gap_seconds": self.max_gap},
            "summary": {"frames": len(frames), "complete_groups": sum(r["status"] == "complete" for r in self.records),
                        "review_frames": sum(len(r["paths"]) for r in self.records if r["status"] == "review")},
            "groups": self.records,
            "frames": {f.path: {"exif": f.raw, **({"issue": f.reason} if f.reason else {})} for f in frames},
        }


def parse_pattern(value):
    try:
        values = [float(v) for v in value.split(",")]
    except ValueError as err:
        raise argparse.ArgumentTypeError("pattern needs comma-separated EV values") from err
    if len(values) < 2 or len(set(values)) != len(values) or not all(map(math.isfinite, values)):
        raise argparse.ArgumentTypeError("declare two or more distinct finite EV values in capture order")
    return values


def save(path, data):
    temp = None
    try:
        with tempfile.NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", delete=False) as stream:
            temp = Path(stream.name)
            stream.write(data)
        temp.replace(path)
    finally:
        if temp:
            temp.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    parser.add_argument("directory", type=Path, help="root of the recursive image scan")
    parser.add_argument("--pattern", type=parse_pattern, default="-2,0,2", help="ordered bias values (EV); use --pattern=-2,0,2")
    parser.add_argument("--tolerance", type=float, default=0.12, help="per-slot EV tolerance")
    parser.add_argument("--max-gap", type=float, default=3.0, help="maximum consecutive same-camera timestamp gap, seconds")
    parser.add_argument("--single-camera", metavar="BODY", help="assert all photographs are from one named body")
    parser.add_argument("-o", "--output", type=Path, help="write JSON atomically; default stdout")
    args = parser.parse_args(argv)
    if not args.directory.is_dir():
        parser.error("input must be an existing directory")
    if not math.isfinite(args.max_gap) or args.max_gap < 0:
        parser.error("max-gap must be finite and nonnegative")
    spacing = sorted(args.pattern)
    if (not math.isfinite(args.tolerance) or args.tolerance < 0
            or any(b-a <= 2 * args.tolerance for a,b in zip(spacing, spacing[1:]))):
        parser.error("EV tolerance must be nonnegative with non-overlapping pattern slots")
    if args.output and args.output.suffix.lower() != ".json":
        parser.error("output requires a .json filename")
    try:
        paths = sorted(p for p in args.directory.rglob("*") if p.is_file() and p.suffix.lower() in SUPPORTED)
        if not paths:
            parser.error("no JPEG/TIFF files found")
        frames = [read_frame(path, args.directory, args.single_camera) for path in paths]
        if args.single_camera:
            for tag in ("serial", "camera_make", "camera_model"):
                identified = {f.raw[tag].casefold() if tag != "serial" else f.raw[tag]
                              for f in frames if f.raw.get(tag)}
                if len(identified) > 1:
                    parser.error(f"single-camera assertion contradicts tagged {tag} values")
        audit = Audit(args.pattern, args.tolerance, args.max_gap)
        report = audit.run(frames)
        report["settings"]["single_camera_assertion"] = args.single_camera
        payload = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        if args.output:
            save(args.output, payload)
        else:
            sys.stdout.write(payload)
    except (OSError, UnicodeError) as err:
        parser.exit(2, f"bracket-manifest: {err}\n")
    print(f'{len(frames)} frames | {report["summary"]["complete_groups"]} complete groups | '
          f'{report["summary"]["review_frames"]} frames to review', file=sys.stderr)
    return int(bool(report["summary"]["review_frames"]))


if __name__ == "__main__":
    sys.exit(main())
