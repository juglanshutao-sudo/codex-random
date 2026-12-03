#!/usr/bin/env python3
"""Generate and independently inspect a discrete-output channel identification cue."""
import argparse
import csv
import json
import os
from pathlib import Path
import tempfile
import wave

import numpy as np
from scipy.io import wavfile

from box_ids import box_id
from vbap import geometry, write_csv

RATE = 24000
BLOCK = RATE // 200  # 5 ms per metering block
BURST = 20 * BLOCK
PERIOD = 40 * BLOCK
GUARD = 50 * BLOCK
FIELDS = ["channel", "box", "enabled", "start_frame", "stop_frame", "expected_pulses"]


def plan(layout, omitted):
    omitted = {box_id(name) for name in omitted}
    boxes, *_ = geometry(layout, omitted)
    start = 0
    slots = []
    for ch, label, _ in boxes:
        enabled = label not in omitted
        stop = start + 2 * GUARD + ch * PERIOD
        slots.append((ch, label, int(enabled), start, stop, ch if enabled else 0))
        start = stop
    return slots


def make(target, slots):
    if target.exists():
        raise ValueError("choose a new output directory")
    target.parent.mkdir(parents=True, exist_ok=True)
    t = np.arange(BURST) / RATE
    ramp = np.minimum(1, np.minimum(t, (BURST-1)/RATE - t) / .005)
    tone = np.rint(32767 * 10**(-24/20) * np.sin(2*np.pi*600*t) * ramp).astype("<i2")
    with tempfile.TemporaryDirectory(dir=target.parent, prefix=".linecheck-") as tmp:
        stage = Path(tmp)/"cue"
        stage.mkdir()
        with wave.open(str(stage/"linecheck.wav"), "wb") as dst:
            dst.setparams((len(slots), 2, RATE, 0, "NONE", "not compressed"))
            for ch, _, _, start, stop, count in slots:
                data = np.zeros((stop-start, len(slots)), dtype="<i2")
                for beat in range(count):
                    offset = GUARD + beat * PERIOD
                    data[offset:offset+BURST, ch-1] = tone
                dst.writeframesraw(data.tobytes())
        write_csv(stage/"slots.csv", FIELDS, slots)
        os.rename(stage, target)


def check(target, slots):
    with (target/"slots.csv").open(encoding="utf-8-sig", newline="") as src:
        if list(csv.reader(src)) != [FIELDS] + [[str(v) for v in slot] for slot in slots]:
            raise ValueError("slots.csv differs from requested layout or disabled boxes")
    rate, decoded = wavfile.read(target/"linecheck.wav")
    if rate != RATE or decoded.dtype != np.int16 or decoded.shape != (slots[-1][4], len(slots)):
        raise ValueError("linecheck.wav: wrong sample format, channel count or duration")
    findings = []
    for ch, label, enabled, start, stop, count in slots:
        part = decoded[start:stop]
        if np.any(part[:, :ch-1]) or np.any(part[:, ch:]):
            raise ValueError(f"linecheck.wav: bleed into a different output in slot {ch}")
        # Read measured block energy from actual PCM. Locate pulse onsets and extents.
        samples = part[:, ch-1].astype(float)
        levels = np.sqrt(np.mean(samples.reshape(-1, BLOCK)**2, axis=1))
        edges = np.flatnonzero(np.diff(np.r_[False, levels > 256, False])).reshape(-1, 2)
        measured = (edges * BLOCK).tolist()
        expected = [[GUARD+i*PERIOD, GUARD+i*PERIOD+BURST] for i in range(count)]
        if measured != expected or (not enabled and samples.any()):
            raise ValueError(f"linecheck.wav: wrong pulses or timing in slot {ch} ({label})")
        peak = int(np.max(np.abs(samples)))
        if enabled and abs(20*np.log10(peak/32768) + 24) > .1:
            raise ValueError(f"linecheck.wav: wrong cue peak in slot {ch} ({label})")
        findings.append(dict(channel=ch, box=label, start_s=start/rate, stop_s=stop/rate,
                             counted_pulses=len(edges), peak_pcm16=peak, bleed_samples=0))
    return dict(sample_rate=rate, duration_s=len(decoded)/rate, slots=findings)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["make", "check"])
    parser.add_argument("layout")
    parser.add_argument("cue_directory", type=Path)
    parser.add_argument("--omit", action="append", type=box_id, default=[])
    args = parser.parse_args()
    try:
        itinerary = plan(args.layout, args.omit)
        if args.action == "make":
            make(args.cue_directory, itinerary)
        print(json.dumps(check(args.cue_directory, itinerary), ensure_ascii=False, indent=2))
    except (ValueError, OSError, wave.Error) as exc:
        parser.exit(2, f"linecheck: {exc}\n")
