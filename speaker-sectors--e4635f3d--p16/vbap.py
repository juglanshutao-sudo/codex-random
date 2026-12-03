#!/usr/bin/env python3
"""Render a mono integer PCM WAV to a horizontal VBAP speaker array."""
import argparse
import csv
import json
import math
import os
from pathlib import Path
import sys
import tempfile
import wave

import numpy as np
from scipy.io import wavfile

from box_ids import box_id

ANGLE_EPS = 1e-6
EDGE_EPS = 1e-10


def table(path, fields):
    with open(path, encoding="utf-8-sig", newline="") as src:
        reader = csv.DictReader(src)
        if reader.fieldnames != fields:
            raise ValueError(f"{path}: expected header {','.join(fields)}")
        rows = list(reader)
        if any(None in row or None in row.values() for row in rows):
            raise ValueError(f"{path}: malformed row")
        return rows


def geometry(path, omit):
    boxes = sorted([(int(r["channel"]), box_id(r["box"]), float(r["az_deg"]))
                    for r in table(path, ["channel", "box", "az_deg"])])
    names = [b[1] for b in boxes]
    if [b[0] for b in boxes] != list(range(1, len(boxes) + 1)):
        raise ValueError("channels must be the unique integers 1 through N")
    if len(set(names)) != len(names) or not all(names):
        raise ValueError("box IDs must be unique and nonempty")
    if not all(math.isfinite(b[2]) for b in boxes):
        raise ValueError("speaker angles must be finite")
    omit = [box_id(name) for name in omit]
    if set(omit) - set(names):
        raise ValueError("unknown omitted box: " + ", ".join(sorted(set(omit) - set(names))))
    active = sorted((b[2] % 360, b[0] - 1) for b in boxes if b[1] not in omit)
    if len(active) < 2:
        raise ValueError("at least two active speakers are required")
    angles, indices = map(np.array, zip(*active))
    gaps = np.diff(np.r_[angles, angles[0] + 360])
    if np.min(gaps) < ANGLE_EPS:
        raise ValueError("active box azimuths coincide within the angular tolerance")
    sectors = []
    for j, span in enumerate(gaps):
        k = (j + 1) % len(angles)
        sectors.append(dict(start=names[indices[j]], end=names[indices[k]],
                            start_deg=float(angles[j]), ccw_span_deg=float(span),
                            covered=bool(span < 180 - ANGLE_EPS)))
    return boxes, angles, indices, gaps, sectors


def gains(az, geom):
    boxes, angles, indices, gaps, _ = geom
    az = np.asarray(az) % 360
    left = (np.searchsorted(angles, az, side="right") - 1) % len(angles)
    right = (left + 1) % len(angles)
    delta = (az - angles[left]) % 360
    span = gaps[left]
    at_l, at_r = delta <= EDGE_EPS, span - delta <= EDGE_EPS
    valid = span < 180 - ANGLE_EPS
    local = np.where(valid & ~at_l & ~at_r)[0]
    out = np.zeros((len(az), len(boxes)))
    a = np.sin(np.deg2rad(span[local] - delta[local]))
    b = np.sin(np.deg2rad(delta[local]))
    norm = np.hypot(a, b)
    out[local, indices[left[local]]] = a / norm
    out[local, indices[right[local]]] = b / norm
    out[at_l, indices[left[at_l]]] = 1
    out[at_r, indices[right[at_r]]] = 1
    return out, valid | at_l | at_r


def track(path, duration):
    rows = table(path, ["time_s", "az_deg"])
    if len(rows) < 2:
        raise ValueError("trajectory needs at least two keys")
    times, az = np.array([(float(r["time_s"]), float(r["az_deg"])) for r in rows]).T
    if not np.isfinite([times, az]).all() or times[0] != 0 or (np.diff(times) <= 0).any():
        raise ValueError("key times must start at zero, increase, and all values must be finite")
    if times[-1] < duration - 1e-10:
        raise ValueError(f"last key must cover source duration ({duration:.9f} s)")
    return times, az


def source(path):
    with wave.open(str(path)) as w:
        if w.getnchannels() != 1 or w.getcomptype() != "NONE" or w.getsampwidth() not in (1, 2, 3, 4):
            raise ValueError("input must be mono 8/16/24/32-bit integer PCM WAV")
        expected = w.getnframes()
    rate, data = wavfile.read(path)
    if len(data) != expected or not len(data):
        raise ValueError("empty or truncated source WAV")
    if data.dtype == np.uint8:
        return rate, (data.astype(float) - 128) / 128
    if data.dtype.kind != "i":
        raise ValueError("input must contain integer PCM")
    return rate, data.astype(float) / (2.0 ** (data.dtype.itemsize * 8 - 1))


def write_csv(path, header, rows):
    with open(path, "w", encoding="utf-8", newline="") as dst:
        writer = csv.writer(dst)
        writer.writerow(header)
        writer.writerows(rows)


def dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def render(args):
    geom = geometry(args.layout, args.omit)
    boxes, _, _, _, sectors = geom
    rate, signal = source(args.source)
    times, az = track(args.path, len(signal) / rate)
    if args.trace_step < 1:
        raise ValueError("trace step must be >= 1 sample")
    target = Path(args.out)
    if target.exists():
        raise ValueError(f"output already exists: {target}. Choose a new output directory")
    target.parent.mkdir(parents=True, exist_ok=True)
    names = [b[1] for b in boxes]
    intervals = []
    open_gap = None
    last = None
    max_delta = power_error = 0.0
    clips = missed = 0
    channel_squares = np.zeros(len(boxes))
    with tempfile.TemporaryDirectory(dir=target.parent, prefix=".vbap-") as stage:
        root = Path(stage) / "result"
        root.mkdir()
        write_csv(root / "channels.csv", ["channel", "box", "az_deg", "enabled"],
                  [(c, name, deg, int(name not in args.omit)) for c, name, deg in boxes])
        with wave.open(str(root / "speakers.wav"), "wb") as out, (root / "trace.csv").open("w", newline="", encoding="utf-8") as log:
            out.setparams((len(boxes), 2, rate, 0, "NONE", "not compressed"))
            writer = csv.writer(log)
            writer.writerow(["frame", "time_s", "az_unwrapped", "state", "active"] + names)
            for start in range(0, len(signal), rate):
                frames = np.arange(start, min(start + rate, len(signal)))
                angle = np.interp(frames / rate, times, az)
                g, ok = gains(angle, geom)
                if not ok.all() and args.on_gap == "error":
                    i = np.flatnonzero(~ok)[0]
                    raise ValueError(f"uncovered frame {frames[i]} ({frames[i]/rate:.6f} s, {angle[i]:.4f} deg). Check layout or explicitly choose --on-gap mute")
                for i in np.flatnonzero(np.diff(np.r_[open_gap is not None, ~ok])):
                    if not ok[i]:
                        open_gap = int(frames[i])
                    else:
                        intervals.append([open_gap, int(frames[i])])
                        open_gap = None
                missed += int(np.count_nonzero(~ok))
                if ok.any():
                    power_error = max(power_error, float(np.abs((g[ok] ** 2).sum(axis=1) - 1).max()))
                join = g if last is None else np.vstack([last, g])
                if len(join) > 1:
                    max_delta = max(max_delta, float(np.abs(np.diff(join, axis=0)).max()))
                last = g[-1]
                pcm = np.rint(signal[frames, None] * g * 32768)
                clips += int(np.count_nonzero((pcm > 32767) | (pcm < -32768)))
                pcm = np.clip(pcm, -32768, 32767).astype("<i2")
                channel_squares += np.square(pcm.astype(float) / 32768).sum(axis=0)
                out.writeframesraw(pcm.tobytes())
                keep = (frames % args.trace_step == 0) | (frames == len(signal) - 1)
                for i in np.flatnonzero(keep):
                    writer.writerow([frames[i], f"{frames[i]/rate:.9f}", f"{angle[i]:.8f}",
                                     "ok" if ok[i] else "gap",
                                     "|".join(names[k] for k in np.flatnonzero(g[i]))] +
                                    [f"{v:.9f}" for v in g[i]])
        if open_gap is not None:
            intervals.append([open_gap, len(signal)])
        result = dict(sample_rate=rate, frames=len(signal), sectors=sectors, gap_policy=args.on_gap,
                      muted_frames=missed, muted_frame_ranges_half_open=intervals,
                      max_covered_power_error=power_error, max_adjacent_gain_change=max_delta,
                      clipped_channel_samples=clips, trace_step_samples=args.trace_step,
                      rms_full_scale_by_box=dict(zip(names, np.sqrt(channel_squares / len(signal)))))
        dump(root / "report.json", result)
        os.rename(root, target)
    print(f"{target}: {len(signal)} frames, {len(boxes)} channels, {missed} muted frames")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="cmd", required=True)
    inspect = commands.add_parser("inspect", help="print the active sectors and uncovered arcs")
    mix = commands.add_parser("render", help="render PCM16 multichannel WAV and evidence")
    for sub in [inspect, mix]:
        sub.add_argument("layout")
        sub.add_argument("--omit", action="append", type=box_id, default=[], metavar="BOX")
    mix.add_argument("path")
    mix.add_argument("source")
    mix.add_argument("out")
    mix.add_argument("--trace-step", type=int, default=240, metavar="SAMPLES")
    mix.add_argument("--on-gap", choices=["error", "mute"], default="error")
    args = parser.parse_args()
    try:
        if args.cmd == "inspect":
            print(json.dumps(geometry(args.layout, args.omit)[-1], indent=2))
        else:
            render(args)
    except (ValueError, OSError, wave.Error, EOFError, csv.Error) as exc:
        parser.exit(2, f"vbap: {exc}\n")


if __name__ == "__main__":
    main()
