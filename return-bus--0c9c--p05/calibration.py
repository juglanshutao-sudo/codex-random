#!/usr/bin/env python3
"""Measure a sample-aligned mix-minus capture with isolated, polarity-coded tones."""
import argparse
import json
import os
import struct
import sys
import tempfile
import wave
from fractions import Fraction
from pathlib import Path

from return_bus import compile_patch, dump, read_patch, require, validate_riff

RATE = 48000
SLOT = 4800
AMPLITUDE = 1024


def pilot():
    # 400 Hz square wave, with quiet bookends for detecting spill or offset.
    return tuple(0 if t < 600 or t >= SLOT-600 else AMPLITUDE*(1 if t//60 % 2 else -1)
                 for t in range(SLOT))


def generate(inputs, output):
    tone = pilot()
    require(not output.exists(), f"output exists: {output}")
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        path = Path(tmp, "pilot.wav")
        with wave.open(str(path), "wb") as w:
            w.setparams((len(inputs), 2, RATE, 0, "NONE", "PCM"))
            frame = struct.Struct("<" + "h"*len(inputs))
            for active in range(len(inputs)):
                values = [0] * len(inputs)
                segment = bytearray()
                for x in tone:
                    values[active] = x
                    segment.extend(frame.pack(*values))
                w.writeframes(segment)
        os.link(path, output)


def measure(cert, folder, tolerance):
    tone = pilot()
    signal_power = sum(x*x for x in tone)
    observed = {}
    failed = []
    for dest, row in cert["matrix"].items():
        with (folder / (dest + ".wav")).open("rb") as raw:
            validate_riff(raw, 2)
            raw.seek(0)
            with wave.open(raw, "rb") as inp:
                require(inp.getparams()[:4] == (1, 2, RATE, SLOT*len(row)),
                        f"{dest}: need aligned mono PCM16 capture, {RATE} Hz, {SLOT*len(row)} frames")
                observed[dest] = {}
                for src in cert["inputs"]:
                    samples = [s for s, in struct.iter_unpack("<h", inp.readframes(SLOT))]
                    require(len(samples) == SLOT, f"{dest}: truncated calibration capture")
                    gain = Fraction(row[src])
                    dot = sum(x*y for x, y in zip(tone, samples))
                    actual = Fraction(dot, signal_power)
                    # Scale against the exact expected linear signal. Half an LSB covers quantization.
                    d, n = gain.denominator, gain.numerator
                    error = Fraction(max(abs(y*d-x*n) for x,y in zip(tone,samples)), d)
                    clipped = any(v in (-32768,32767) for v in samples)
                    ok = error <= tolerance + Fraction(1,2) and not clipped
                    observed[dest][src] = dict(expected=str(gain), measured=str(actual),
                                                peak_error_lsb=str(error), at_full_scale=clipped, ok=ok)
                    if not ok:
                        failed.append([dest, src])
    return dict(format="return-bus/calibration-1", patch_sha256=cert["patch_sha256"],
                tolerance_lsb=tolerance, measured_ok=not failed, failures=failed, cells=observed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    new = sub.add_parser("make", help="write an interleaved calibration input")
    new.add_argument("patch", type=Path)
    new.add_argument("pilot_wav", type=Path)
    read = sub.add_parser("measure", help="compare synchronized mono captures with the expected matrix")
    read.add_argument("patch", type=Path)
    read.add_argument("captures", type=Path)
    read.add_argument("--tolerance", type=int, default=1, help="extra allowed peak sample error, in PCM16 LSB")
    args = parser.parse_args()
    try:
        cert = compile_patch(read_patch(args.patch))
        require(cert["routing_ok"], "intended patch fails routing audit")
        if args.action == "make":
            generate(cert["inputs"], args.pilot_wav)
            print(dump(dict(input_order=cert["inputs"], slot_frames=SLOT, sample_rate=RATE,
                            frames=len(cert["inputs"])*SLOT)), end="")
            return 0
        require(0 <= args.tolerance <= 32767, "tolerance must be 0..32767 LSB")
        report = measure(cert, args.captures, args.tolerance)
        print(dump(report), end="")
        return 0 if report["measured_ok"] else 2
    except (OSError, ValueError, wave.Error, EOFError) as exc:
        print(f"return-bus calibration: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
