"""Measure calibrated optical piano-roll segments and write an auditable raw MIDI."""
import argparse
import csv
import hashlib
import itertools
import json
import math
import os
import re
import struct
import sys
import tempfile
from bisect import bisect_right
from dataclasses import dataclass
from pathlib import Path

from PIL import Image


def integer(value, name, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{name} must be an integer in [{low}, {high}]")
    return value


def choice(value, name, allowed):
    if value not in allowed:
        raise ValueError(f"{name} must be one of {', '.join(allowed)}")
    return value


def identifier(value, name):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", value):
        raise ValueError(f"{name} must contain 1–40 letters, numbers, hyphens or underscores")
    return value


def inputs(config):
    axis = choice(config["axis"], "axis", ("x", "y"))
    rate = config["pixels_per_second"]
    if type(rate) not in (int, float) or not 0.1 <= rate <= 100000:
        raise ValueError("pixels_per_second must be in [0.1, 100000]")
    radius = integer(config.get("radius", 1), "radius", 0, 50)
    threshold = integer(config.get("threshold", 127), "threshold", 0, 255)
    minimum = integer(config.get("minimum_length", 1), "minimum_length", 1, 1000000)
    tracks = config["tracks"]
    segments = config["segments"]
    if not isinstance(tracks, list) or not 1 <= len(tracks) <= 128:
        raise ValueError("tracks must contain 1–128 calibrated lanes")
    if not isinstance(segments, list) or not segments:
        raise ValueError("segments must be a nonempty list")
    for track in tracks:
        identifier(track["label"], "track label")
        integer(track["position"], "position", 0, 2**31 - 1)
        integer(track["pitch"], "pitch", 0, 127)
    for key in ("label", "pitch"):
        if len({track[key] for track in tracks}) != len(tracks):
            raise ValueError(f"track {key} values must be distinct")
    centers = sorted(track["position"] for track in tracks)
    if any(b - a <= 2 * radius for a, b in zip(centers, centers[1:])):
        raise ValueError("calibrated track sampling bands overlap")
    return axis, rate, radius, threshold, minimum, tracks, segments


@dataclass
class Scan:
    name: str
    offset: int
    stop: int
    runs: list
    digest: str
    dimensions: tuple
    reverse: bool
    drift: tuple


def intervals(bits, offset):
    """Half-open runs of dark/light foreground on one tracker."""
    pos = offset
    result = []
    for present, group in itertools.groupby(bits):
        end = pos + sum(1 for _ in group)
        if present:
            result.append((pos, end))
        pos = end
    return result


def scan_image(spec, base, axis, tracks, radius, cutoff):
    name = identifier(spec["id"], "segment id")
    start = integer(spec["offset"], "segment offset", 0, 0x0fffffff)
    reverse = choice(spec["direction"], "direction", ("forward", "reverse")) == "reverse"
    dark = choice(spec["polarity"], "polarity", ("dark", "light")) == "dark"
    shift = spec.get("shift", [0, 0])
    if not isinstance(shift, list) or len(shift) != 2:
        raise ValueError("shift must give the two cross-track offsets in time order")
    drift = tuple(integer(x, "shift", -100000, 100000) for x in shift)
    cutoff = integer(spec.get("threshold", cutoff), "segment threshold", 0, 255)
    path = base / spec["image"]
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
        stream.seek(0)
        with Image.open(stream) as original:
            if original.width * original.height > 80000000:
                raise ValueError(f"{name}: split scans larger than 80 megapixels")
            if getattr(original, "n_frames", 1) != 1:
                raise ValueError(f"{name}: extract individual frames into segments")
            dimensions = original.size
            gray = original.convert("L")
    # All following coordinates use the time axis horizontally in playback order.
    if axis == "y":
        gray = gray.transpose(Image.Transpose.TRANSPOSE)
    if reverse:
        gray = gray.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    length, height = gray.size
    if start + length > 0x0fffffff:
        raise ValueError(f"{name}: global row exceeds MIDI delta limit")
    mask = gray.point(lambda v: 255 if (v <= cutoff if dark else v >= cutoff) else 0)
    shifts = [round(drift[0] + x * (drift[1] - drift[0]) / max(1, length - 1))
              for x in range(length)] if drift[0] != drift[1] else None
    pixels = mask.load()
    runs = []
    for track in tracks:
        y = track["position"]
        if y + min(drift) - radius < 0 or y + max(drift) + radius >= height:
            raise ValueError(f"{name}: {track['label']} sampling band outside image")
        if shifts is None:
            strips = [mask.crop((0, y + drift[0] + d, length, y + drift[0] + d + 1)).tobytes()
                      for d in range(-radius, radius + 1)]
            if radius == 0:
                bits = (p != 0 for p in strips[0])
            else:
                bits = (sum(column) > radius * 255 for column in zip(*strips))
        else:
            bits = (sum(pixels[x, y + shifts[x] + d] for d in range(-radius, radius + 1))
                    > radius * 255 for x in range(length))
        runs.append(intervals(bits, start))
    return Scan(name, start, start + length, runs, digest, dimensions, reverse, drift)


def merge_track(scans, idx, minimum, policy, track, conflicts):
    # Sweep observed spans rather than materializing a full-roll pixel matrix.
    changes = {}
    for i, scan in enumerate(scans):
        changes.setdefault(scan.offset, []).append(("view", i, True))
        changes.setdefault(scan.stop, []).append(("view", i, False))
        for a, b in scan.runs[idx]:
            changes.setdefault(a, []).append(("hole", i, True))
            changes.setdefault(b, []).append(("hole", i, False))
    views, holes = set(), set()
    active = None
    notes = []
    points = sorted(changes)
    for pos, end in zip(points, points[1:]):
        for kind, i, entered in changes[pos]:
            state = views if kind == "view" else holes
            (state.add if entered else state.discard)(i)
        if not views:
            raise ValueError(f"unscanned interval [{pos}, {end})")
        if holes and holes != views:
            if policy == "reject":
                raise ValueError(f"overlap disagrees on {track['label']} [{pos}, {end}); "
                                 "check registration/polarity or select prefer_first")
            conflicts.append((track["label"], pos, end,
                              ",".join(scans[i].name for i in sorted(holes)),
                              ",".join(scans[i].name for i in sorted(views - holes))))
        if min(views) in holes:
            if active is None:
                active = [pos, end, set(holes)]
                notes.append(active)
            else:
                active[1] = end
                active[2].update(holes)
        else:
            active = None
    return [(a, b, sorted(support)) for a, b, support in notes if b - a >= minimum]


def phrase_runs(runs, tolerance):
    """Group measured runs separated by at most the chosen paper-bridge width."""
    group = []
    for run in runs:
        if group and run[0] - group[-1][1] > tolerance:
            yield group
            group = []
        group.append(run)
    if group:
        yield group


def source_evidence(note, idx, scans, axis, group):
    for start, end, support in group:
        for i in support:
            scan = scans[i]
            source = scan.runs[idx]
            j = bisect_right(source, start, key=lambda span: span[1])
            while j < len(source) and source[j][0] < end:
                a, b = source[j]
                lo, hi = max(start, a), min(end, b)
                local = ((scan.stop-hi, scan.stop-lo) if scan.reverse else
                         (lo-scan.offset, hi-scan.offset))
                yield (note, scan.name, axis, lo, hi, *local)
                j += 1


def vlq(value):
    encoded = [value & 127]
    value >>= 7
    while value:
        encoded.append(128 | (value & 127))
        value >>= 7
    return bytes(reversed(encoded))


def midi(events, rate, extent):
    # One MIDI tick per scanned pixel preserves every boundary, including repeats.
    ppqn = min(960, max(1, math.floor(rate)))
    tempo = round(1000000 * ppqn / rate)
    track = bytearray(b"\x00\xff\x51\x03" + tempo.to_bytes(3, "big"))
    last = 0
    for pos, on, pitch in sorted(events):
        track.extend(vlq(pos - last))
        track.extend((0x90 if on else 0x80, pitch, 80 if on else 0))
        last = pos
    track.extend(vlq(extent - last) + b"\xff\x2f\x00")
    return (b"MThd" + struct.pack(">IHHH", 6, 0, 1, ppqn) +
            b"MTrk" + struct.pack(">I", len(track)) + track), ppqn, tempo


def table(path, columns, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        out = csv.writer(handle, lineterminator="\n")
        out.writerow(columns)
        out.writerows(rows)


def decode(calibration, dest):
    config = json.loads(calibration.read_text(encoding="utf-8"))
    axis, rate, radius, cutoff, minimum, tracks, specs = inputs(config)
    policy = choice(config.get("overlap", "reject"), "overlap", ("reject", "prefer_first"))
    bridge_gap = integer(config.get("bridge_gap_px", 0), "bridge_gap_px", 0, 1000000)
    scans = [scan_image(spec, calibration.parent, axis, tracks, radius, cutoff) for spec in specs]
    if len({scan.name for scan in scans}) != len(scans):
        raise ValueError("segment ids must be unique")
    if min(s.offset for s in scans) != 0:
        raise ValueError("the excerpt timeline must start at offset 0")
    stop = max(s.stop for s in scans)
    notes, conflicts = [], []
    for idx, track in enumerate(tracks):
        runs = merge_track(scans, idx, minimum, policy, track, conflicts)
        for group in phrase_runs(runs, bridge_gap):
            notes.append((group[0][0], group[-1][1], track["pitch"], idx, group))
    events, rows, evidence, bridges = [], [], [], []
    for k, (start, end, pitch, idx, group) in enumerate(sorted(notes), 1):
        note = f"N{k:04}"
        events.extend([(start, 1, pitch), (end, 0, pitch)])
        rows.append((note, tracks[idx]["label"], pitch, start, end, end-start, f"{start/rate:.6f}",
                     f"{(end-start)/rate:.6f}", int(start == 0), int(end == stop)))
        evidence.extend(source_evidence(note, idx, scans, axis, group))
        bridges.extend((note, left[1], right[0], right[0]-left[1])
                       for left, right in zip(group, group[1:]))
    data, ppqn, tempo = midi(events, rate, stop)
    table(dest / "notes.csv", ("note","track","midi_pitch","start_px","end_px","length_px",
          "start_seconds","duration_seconds","open_at_start","open_at_end"), rows)
    table(dest / "evidence.csv", ("note","segment","source_axis","global_from","global_to",
          "source_from","source_to"), evidence)
    table(dest / "conflicts.csv", ("track","from_px","to_px","foreground","background"), conflicts)
    table(dest / "bridges.csv", ("note","from_px","to_px","length_px"), bridges)
    (dest / "roll.mid").write_bytes(data)
    manifest = {"version":1, "axis":axis, "pixels_per_second":rate, "length_px":stop,
                "note_count":len(notes), "bridged_gaps":len(bridges), "conflict_spans":len(conflicts), "mode":policy,
                "midi_ppqn":ppqn, "tempo_us_per_quarter":tempo, "calibration":config,
                "scans":[{"id":s.name, "size":s.dimensions, "from":s.offset, "to":s.stop,
                          "sha256":s.digest} for s in scans]}
    (dest / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+"\n",
                                        encoding="utf-8")
    return len(rows)


def run(calibration, out):
    if out.exists():
        raise ValueError(f"output already exists: {out}")
    with tempfile.TemporaryDirectory(dir=out.parent) as parent:
        stage = Path(parent) / "stage"
        stage.mkdir()
        count = decode(calibration, stage)
        out.mkdir()  # Exclusive reservation against other instances.
        try:
            os.replace(stage, out)
        except OSError:
            out.rmdir()
            raise
    return count


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("calibration", type=Path)
    parser.add_argument("output", type=Path, help="new report directory, with existing parent")
    args = parser.parse_args()
    try:
        print(f"{run(args.calibration, args.output)} notes → {args.output}")
    except (KeyError, TypeError, ValueError, OSError, Image.DecompressionBombError) as error:
        sys.exit(f"roll: {error}")
