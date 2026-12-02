"""Run the reproducible Foldback Bench experiment or inspect a single tone."""
import argparse
import csv
import itertools
import json
import sys
import wave
from pathlib import Path

import numpy as np

from foldback import METHODS, converter, tone_probe

RATES = [(48000, 16000), (44100, 16000), (48000, 44100)]
PHASES = (.19, 1.13)


def experiment():
    rows = []
    for source, target in RATES:
        stops = (1.02, 1.045, 1.065) if target == 44100 else (1.15, 1.3125, 1.625)
        bands = {"pass": (.20, .50, .75), "transition": (.90, .98), "stop": stops}
        for band, fractions in bands.items():
            for fraction, phase, method in itertools.product(fractions, PHASES, METHODS):
                # 200 ms contains an integer number of cycles for every 5 Hz multiple.
                hz = round(fraction*target/2/5)*5
                row = tone_probe(source, target, hz, phase, method)
                rows.append(dict(band=band, **row))
    return rows


def verdict(rows):
    baselines = {(r["source_hz"],r["target_hz"],r["input_hz"],r["phase_rad"]): r["total_db"]
                 for r in rows if r["method"] == "linear"}
    pass_errors, suppression, violations = [], [], []
    for r in rows:
        if r["method"] != "long":
            continue
        key = (r["source_hz"],r["target_hz"],r["input_hz"],r["phase_rad"])
        if r["band"] == "pass":
            error = abs(r["tone_db"])
            pass_errors.append(error)
            if error >= .25:
                violations.append({"hypothesis":"passband", "case":key, "abs_db":error})
        if r["band"] == "stop":
            delta = baselines[key]-r["total_db"]
            suppression.append(delta)
            if delta < 40:
                violations.append({"hypothesis":"foldback", "case":key, "delta_db":delta})
    return dict(rows=len(rows), pass_cases=len(pass_errors), stop_cases=len(suppression),
                worst_pass_abs_db=max(pass_errors), smallest_stop_advantage_db=min(suppression),
                violations=violations)


def draw(rows, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 3, figsize=(11.5, 3.9), sharey=True, layout="constrained")
    colors = {"linear":"#ac4f17", "short":"#7762b5", "long":"#087a77"}
    for ax, (source,target) in zip(axes, RATES):
        ax.axvline(1, color="#555555", linewidth=.9, linestyle=":")
        for method in METHODS:
            pts = [r for r in rows if (r["source_hz"],r["target_hz"],r["phase_rad"],r["method"])
                   == (source,target,PHASES[0],method)]
            ax.plot([r["input_hz"]/(target/2) for r in pts],[r["total_db"] for r in pts],
                    color=colors[method], marker="o", markersize=4, label=method)
        ax.set_title(f"{source/1000:g} → {target/1000:g} kHz")
        ax.set_xlabel("Input frequency / target Nyquist")
        ax.grid(alpha=.18)
    axes[0].set_ylabel("Total output RMS / input RMS (dB)")
    axes[0].legend(frameon=False)
    fig.suptitle("Foldback Bench  |  measured tones, phase 0.19 rad")
    fig.savefig(path, dpi=150)
    plt.close(fig)


def write_wave(path, signal, rate):
    if np.max(abs(signal)) >= 1:
        raise ValueError("signal exceeds shared PCM headroom")
    pcm = np.round(signal*32767).astype("<i2")
    with wave.open(str(path), "wb") as out:
        out.setparams((1,2,rate,0,"NONE","not compressed"))
        out.writeframes(pcm.tobytes())


def listening(directory):
    fs, ft, seconds = 48000, 16000, 2
    t = np.arange(fs*seconds)/fs
    # Twenty-millisecond raised-cosine fades on both ends preserve the middle.
    envelope = np.sin(np.pi/2*np.clip(np.minimum(t, seconds-t)/.02, 0, 1))**2
    slope = (15000-1800)/seconds
    sweep = .24*np.sin(2*np.pi*(1800*t + .5*slope*t*t))
    pair = .14*np.sin(2*np.pi*440*t) + .22*np.sin(2*np.pi*13000*t)
    for name, source in (("sweep", sweep*envelope), ("two-tone", pair*envelope)):
        write_wave(directory/f"{name}-source.wav", source, fs)
        for method in METHODS:
            write_wave(directory/f"{name}-{method}.wav", converter(fs, ft, method)(source), ft)


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    rows = experiment()
    with (out/"measurements.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    result = verdict(rows)
    contents = json.dumps(result, indent=2)
    (out/"verdict.json").write_text(contents+"\n", encoding="utf-8")
    draw(rows, out/"response.png")
    listening(out)
    from bandwidth import run_study
    run_study(out, RATES, PHASES)
    print(contents)
    return int(bool(result["violations"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    batch = commands.add_parser("run", help="write full experiment, chart, and PCM listening files")
    batch.add_argument("--out", type=Path, default=Path("results"))
    probe = commands.add_parser("probe", help="measure one steady-state sine with all methods")
    for name in ("source", "target", "hz"):
        probe.add_argument("--"+name, type=float if name == "hz" else int, required=True)
    probe.add_argument("--phase", type=float, default=.19)
    args = parser.parse_args()
    try:
        if args.command == "run":
            return run(args.out)
        rows = [tone_probe(args.source,args.target,args.hz,args.phase,m) for m in METHODS]
        print(json.dumps(rows, indent=2))
        return 0
    except (ValueError, OSError) as exc:
        parser.exit(2, f"foldback: {exc}\n")


if __name__ == "__main__":
    sys.exit(main())
