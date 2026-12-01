"""Run a synthetic microphone array lab from an editable JSON scene sheet."""
import argparse
import csv
import json
import math
from pathlib import Path
import re
import sys
import wave

import numpy as np

from model import arrival_offsets, oracle, scan, synthesize


def finite(value, label, positive=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{label} must be a finite number")
    if positive and value <= 0:
        raise ValueError(f"{label} must be positive")
    return value


def prepare(config):
    speed = finite(config["speed_m_s"], "sound speed", True)
    duration = finite(config["duration_s"], "duration", True)
    step = finite(config["scan_step_deg"], "scan step", True)
    count = 360 / step
    if not 4 <= count <= 7200 or abs(count - round(count)) > 1e-8:
        raise ValueError("scan step must divide 360 into 4 to 7200 directions")
    angles = np.arange(round(count)) * step - 180
    scenes = []
    ids = set()
    for scene in config["scenes"]:
        name = scene["id"]
        if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,59}", name) or name in ids:
            raise ValueError("each scene needs a unique lowercase id")
        ids.add(name)
        pos = np.array(config["arrays"][scene["array"]], dtype=float)
        if pos.ndim != 2 or pos.shape[1] != 2 or not 2 <= len(pos) <= 32 or not np.isfinite(pos).all():
            raise ValueError("array needs 2–32 finite (x,y) microphone coordinates in metres")
        fs = finite(scene["fs_hz"], "sample rate", True)
        if fs != int(fs) or fs > 192000:
            raise ValueError("sample rate must be a whole number up to 192000")
        n = duration * fs
        if n < 8 or n > 131072 or not math.isclose(n, round(n), abs_tol=1e-8, rel_tol=0):
            raise ValueError("duration times rate must be an integer from 8 to 131072")
        truth = finite(scene["angle_deg"], "angle") % 360
        components = config["signals"][scene["signal"]]
        if not components:
            raise ValueError("a signal needs at least one sinusoid")
        bins = set()
        for hz, amplitude, phase in components:
            finite(hz, "frequency", True)
            finite(amplitude, "amplitude", True)
            finite(phase, "phase")
            bin_id = round(hz * duration)
            if hz >= fs / 2 or not math.isclose(hz * duration, bin_id, rel_tol=0, abs_tol=1e-8):
                raise ValueError(f"{name}: require positive bin-centred frequencies below Nyquist")
            if bin_id in bins or bin_id == 0:
                raise ValueError("signal frequencies must use distinct positive bins")
            bins.add(bin_id)
        scenes.append((name, pos, truth, int(fs), round(n), components))
    if not scenes:
        raise ValueError("provide at least one scene")
    return speed, angles, scenes


def circular_error(value, truth):
    return float(abs((value - truth + 180) % 360 - 180))


def summarize(angles, power, truth):
    best = float(power.max())
    if np.ptp(power) <= 1e-12 * best:
        return {"status": "flat", "candidates_deg": [], "estimate_deg": None,
                "estimate_error_deg": None, "nearest_candidate_error_deg": None,
                "half_power_total_deg": 360.}
    local = (power >= np.roll(power, 1)) & (power >= np.roll(power, -1))
    comparable = power >= best * 10**(-0.1 / 10)
    candidates = angles[local & comparable]
    # Sorting by direction makes exact-power ties reproducible without using truth.
    winners = angles[local & np.isclose(power, best, rtol=1e-12, atol=0)]
    estimate = float(winners[0])
    return {"status": "ambiguous" if len(candidates) > 1 else "single-peak",
            "candidates_deg": candidates.tolist(), "estimate_deg": estimate,
            "estimate_error_deg": circular_error(estimate, truth),
            "nearest_candidate_error_deg": min(circular_error(x, truth) for x in candidates),
            "half_power_total_deg": float(np.count_nonzero(power >= best / 2) * 360 / len(angles))}


def write_audio(path, pressure, fs):
    scale = 30000 / np.max(abs(pressure))
    pcm = np.rint(pressure.T * scale).astype("<i2")
    with wave.open(str(path), "wb") as wav:
        wav.setparams((len(pressure), 2, fs, pressure.shape[1], "NONE", "uncompressed"))
        wav.writeframes(pcm.tobytes())
    return scale


def figure(path, name, pos, truth, angles, power, rounded, summary):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, (ax, graph) = plt.subplots(1, 2, figsize=(9, 3.5), width_ratios=[1, 2],
                                    constrained_layout=True)
    fig.suptitle(name, x=0.02, ha="left", fontweight="bold")
    cm = pos * 100
    ax.scatter(*cm.T, color="#166d73", s=50, zorder=3)
    r = np.radians(truth)
    extent = max(1., abs(cm).max() * 1.3)
    ax.annotate("", xy=(extent*.82*np.cos(r), extent*.82*np.sin(r)), xytext=(0, 0),
                arrowprops={"arrowstyle": "->", "color": "#bd5037", "lw": 2})
    ax.set(xlabel="x (cm)", ylabel="y (cm)", title="Microphones and source bearing",
           xlim=(-extent, extent), ylim=(-extent, extent), aspect="equal")
    graph.set(xlabel="Azimuth from +x (degrees)", ylabel="Power (dB re. fractional peak)",
              title="Measured delay-and-sum response", xticks=[-180,-90,0,90,180],
              xlim=(-180, 180), ylim=(-35, 1.5))
    for values, label, color, line in [(rounded, "Whole samples", "#777680", "--"),
                                        (power, "Fractional", "#166d73", "-")]:
        closed = np.r_[values, values[0]]
        graph.plot(np.r_[angles, 180], 10*np.log10(np.maximum(1e-12, closed / power.max())),
                   line, color=color, lw=1.6, label=label)
    graph.axvline((truth+180)%360-180, color="#bd5037", lw=1.5, ls=":", label="Truth")
    for candidate in summary["candidates_deg"]:
        graph.plot(candidate, 10*np.log10(power[angles == candidate][0]/power.max()),
                   "o", color="#166d73", ms=4)
    graph.legend(loc="lower left", frameon=True, fontsize=8)
    for a in (ax, graph):
        a.grid(alpha=.2)
        a.spines[["right", "top"]].set_visible(False)
    fig.savefig(path, dpi=135)
    plt.close(fig)


def run(config, out):
    speed, angles, scenes = prepare(config)
    out.mkdir(parents=True, exist_ok=True)
    records = []
    for name, pos, truth, fs, n, components in scenes:
        scene_out = out / name
        scene_out.mkdir(exist_ok=True)
        p = synthesize(pos, truth, speed, fs, n, components)
        power = scan(p, pos, angles, speed, fs)
        rounded = scan(p, pos, angles, speed, fs, integer=True)
        ideal = oracle(pos, angles, truth, speed, components)
        result = summarize(angles, power, truth)
        np.save(scene_out / "pressure.npy", p, allow_pickle=False)
        scale = write_audio(scene_out / "microphones.wav", p, fs)
        with (scene_out / "scan.csv").open("w", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["angle_deg", "fractional_power", "rounded_power", "pairwise_oracle"])
            writer.writerows(zip(angles, power, rounded, ideal))
        figure(scene_out / "response.png", name, pos, truth, angles, power, rounded, result)
        result.update(id=name, truth_deg=(truth+180)%360-180, fs_hz=fs, samples=n,
                      aperture_m=float(np.linalg.norm(pos[:,None,:]-pos[None,:,:], axis=2).max()),
                      span_samples=float(np.ptp(arrival_offsets(pos, truth, speed)) * fs),
                      rounded_maximizers_deg=angles[np.isclose(rounded, rounded.max(), rtol=1e-12, atol=0)].tolist()
                      if result["status"] != "flat" else [],
                      max_relative_curve_error=float(abs(power-ideal).max()/ideal.max()),
                      pcm_counts_per_pressure=scale)
        records.append(result)
        print(f"{name:18} {result['status']:12} candidates {result['candidates_deg']}")
    (out / "results.json").write_text(json.dumps(records, indent=2, allow_nan=False) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scene_sheet", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        run(json.loads(args.scene_sheet.read_text()), args.out)
    except (ValueError, KeyError, OSError, TypeError, OverflowError) as exc:
        sys.exit(f"Scene error: {exc}")


if __name__ == "__main__":
    main()
