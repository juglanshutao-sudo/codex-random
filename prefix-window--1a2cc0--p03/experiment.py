"""Command line entry point for Prefix Window."""
import argparse
import csv
import json
from pathlib import Path
import sys

from receiver import CHANNELS, Transmission, qpsk, taps_json


def single_config(options):
    n = options.n
    if not 2 <= n <= 1024:
        raise ValueError("use 2 ≤ N ≤ 1024")
    taps = CHANNELS[options.channel or "strong"]
    if options.tap:
        parsed = []
        for entry in options.tap:
            delay, separator, gain = entry.partition(":")
            if not separator:
                raise ValueError("tap format is DELAY:GAIN, e.g. 4:0.2-0.1j")
            parsed.append((int(delay), complex(gain)))
        taps = tuple(parsed)
    tx = Transmission(qpsk(n, options.seed), options.cp, taps)
    return tx, tx.conditioning() | {"n": n, "cp": options.cp, "channel": options.channel or
                ("custom" if options.tap else "strong"),
                "taps": taps_json(taps), "seed": options.seed}


def write_rows(path, rows):
    with Path(path).open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def carrier_rows(tx, result):
    for k in range(tx.n):
        z = result.timing_equalized[k]
        yield {"k": k, "h_real": tx.h[k].real, "h_imag": tx.h[k].imag,
               "usable": bool(tx.active[k]), "target_real": tx.target[k].real,
               "target_imag": tx.target[k].imag, "observed_real": result.observed[k].real,
               "observed_imag": result.observed[k].imag, "ideal_with_cfo_real": result.ideal[k].real,
               "ideal_with_cfo_imag": result.ideal[k].imag,
               "timing_equalized_real": z.real if tx.active[k] else "",
               "timing_equalized_imag": z.imag if tx.active[k] else "",
               "timing_abs_error": result.bin_errors[k]}


def main():
    parser = argparse.ArgumentParser(description="OFDM window measurement, noiseless complex baseband.")
    group = parser.add_subparsers(dest="command", required=True)
    measure = group.add_parser("measure", help="inspect one FFT window")
    sweep = group.add_parser("sweep", help="export an inclusive offset scan")
    for action in (measure, sweep):
        action.add_argument("--n", type=int, default=32, help="number of subcarriers")
        action.add_argument("--cp", type=int, default=8, help="prefix, samples")
        action.add_argument("--seed", type=int, default=7)
        action.add_argument("--cfo", type=float, default=0, help="offset in carrier spacings")
        channel = action.add_mutually_exclusive_group()
        channel.add_argument("--channel", choices=CHANNELS)
        channel.add_argument("--tap", action="append", help="repeat DELAY:COMPLEX_GAIN")
    measure.add_argument("--offset", type=int, default=-4, help="samples after nominal start")
    measure.add_argument("--carriers", type=Path, help="write per-bin complex measurements to CSV")
    sweep.add_argument("--span", type=int, nargs=2, default=(-10, 6), metavar=("MIN", "MAX"))
    sweep.add_argument("--out", type=Path, required=True, help="destination CSV")
    study = group.add_parser("study", help="run all preregistered conditions, diagnostics and chart")
    study.add_argument("--out", type=Path, required=True)
    options = parser.parse_args()
    try:
        if options.command == "study":
            from study import run
            run(options.out)
            return
        tx, config = single_config(options)
        if options.command == "measure":
            observation = tx.observe(options.offset, options.cfo)
            print(json.dumps(config | observation.metrics, indent=2, allow_nan=False))
            if options.carriers:
                write_rows(options.carriers, list(carrier_rows(tx, observation)))
            return
        low, high = options.span
        if low > high or low < tx.available[0] or high > tx.available[1]:
            raise ValueError(f"ordered span must be within {tx.available}")
        rows = [config | tx.observe(offset, options.cfo).metrics for offset in range(low, high+1)]
        write_rows(options.out, rows)
        print(f"{len(rows)} windows -> {options.out}")
    except (ValueError, OSError) as problem:
        parser.exit(2, f"error: {problem}\n")


if __name__ == "__main__":
    main()
