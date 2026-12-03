#!/usr/bin/env python3
"""Audit a render independently with SciPy's WAV decoder and matrix solves."""
import argparse
import csv
import json
from pathlib import Path
import sys

import numpy as np
from scipy.io import wavfile


def rows(path):
    with open(path, encoding="utf-8-sig", newline="") as src:
        return list(csv.DictReader(src))


def audit(layout, path, source, folder, omit=()):
    folder = Path(folder)
    physical = sorted(rows(layout), key=lambda r: int(r["channel"]))
    enabled = [r for r in physical if r["box"] not in omit]
    channels = rows(folder / "channels.csv")
    expected_map = [(int(r["channel"]), r["box"], float(r["az_deg"]), int(r in enabled)) for r in physical]
    file_map = [(int(r["channel"]), r["box"], float(r["az_deg"]), int(r["enabled"])) for r in channels]
    if file_map != expected_map:
        raise ValueError("exported channel map differs from supplied layout / disabled list")
    rate, pcm = wavfile.read(source)
    rate_out, decoded = wavfile.read(folder / "speakers.wav")
    if rate_out != rate or decoded.shape != (len(pcm), len(physical)) or decoded.dtype != np.int16:
        raise ValueError("sample rate, frame count, channel count or encoding mismatch")
    signal = pcm.astype(float)
    if pcm.dtype == np.uint8:
        signal = (signal - 128) * 256
    else:
        signal /= 2.0 ** (pcm.dtype.itemsize * 8 - 16)
    keys = rows(path)
    target = np.interp(np.arange(len(signal))/rate, [float(k["time_s"]) for k in keys],
                       [float(k["az_deg"]) for k in keys]) % 360
    dirs = np.deg2rad([float(r["az_deg"]) for r in physical])
    axes = np.column_stack([np.cos(dirs), np.sin(dirs)])
    target_vec = np.column_stack([np.cos(np.deg2rad(target)), np.sin(np.deg2rad(target))])
    expected = np.zeros(decoded.shape, dtype=float)
    ordered = sorted(enabled, key=lambda row: float(row["az_deg"]) % 360)
    for a, b in zip(ordered, ordered[1:] + ordered[:1]):
        start = float(a["az_deg"])
        width = (float(b["az_deg"]) - start) % 360
        col, nxt = int(a["channel"]) - 1, int(b["channel"]) - 1
        relative = (target - start) % 360
        on_axis = np.minimum(relative, 360 - relative) <= 1e-10
        expected[on_axis, col] = 1
        if width >= 180 - 1e-6:
            continue
        ii = np.flatnonzero((relative > 1e-10) & (relative < width - 1e-10))
        basis = axes[[col, nxt]].T
        coef = np.linalg.solve(basis, target_vec[ii].T).T
        coef /= np.linalg.norm(coef, axis=1, keepdims=True)
        expected[np.ix_(ii, [col, nxt])] = coef
    reference = np.rint(expected * signal[:, None]).clip(-32768, 32767)
    max_lsb = int(np.max(np.abs(decoded.astype(float) - reference)))
    active = expected.any(axis=1)
    edge = np.flatnonzero(np.diff(np.r_[False, ~active, False])).reshape(-1, 2)
    report = json.loads((folder / "report.json").read_text())
    if edge.tolist() != report["muted_frame_ranges_half_open"] or int((~active).sum()) != report["muted_frames"]:
        raise ValueError("reported gap intervals disagree with independently solved trajectory")
    if max_lsb > 1 or np.any(decoded[~active]):
        raise ValueError(f"PCM differs from independent routing (max {max_lsb} LSB)")
    vec = (decoded.astype(float) @ axes) * np.sign(signal)[:, None]
    audible = active & (np.abs(signal) >= 512) & (np.linalg.norm(vec, axis=1) >= 128)
    recovered = np.degrees(np.arctan2(vec[:, 1], vec[:, 0])) % 360
    errors = np.abs((recovered[audible] - target[audible] + 180) % 360 - 180)
    rms = np.sqrt(np.mean((decoded.astype(float)/32768) ** 2, axis=0))
    names = [row["box"] for row in physical]
    if not np.allclose(rms, [report["rms_full_scale_by_box"][n] for n in names], atol=1e-12, rtol=0):
        raise ValueError("per-channel RMS differs from render report")
    return dict(frames=len(signal), sample_rate=rate, pcm_max_difference_lsb=max_lsb,
                decoded_direction_frames=int(audible.sum()),
                max_decoded_direction_error_deg=float(errors.max()) if errors.size else None,
                rms_full_scale=dict(zip(names, rms)), muted_frame_ranges_half_open=edge.tolist(),
                muted_frames=int((~active).sum())), (target, recovered, audible, decoded, signal)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ["layout", "path", "source", "folder"]:
        p.add_argument(key)
    p.add_argument("--omit", action="append", default=[])
    a = p.parse_args()
    try:
        result, _ = audit(a.layout, a.path, a.source, a.folder, a.omit)
        print(json.dumps(result, indent=2))
    except (OSError, ValueError, KeyError) as exc:
        sys.exit(f"verify: {exc}")
