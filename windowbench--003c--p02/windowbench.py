"""WindowBench | finite-record spectral amplitude and two-tone measurements."""
import argparse
import math
from pathlib import Path

from experiment import example, grid_agreement, trial_matrix
from spectral import calibration, write_table


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("calibrate", "run", "example", "sensitivity", "noise"):
        command = sub.add_parser(name)
        command.add_argument("--out", type=Path, default=Path("results"))
        if name == "example":
            command.add_argument("--offset", type=float, default=.25)
            command.add_argument("--spacing", type=float, default=3)
            command.add_argument("--level-db", type=float, default=-12)
            command.add_argument("--phase", type=float, default=90)
            command.add_argument("--padding", type=int, choices=[8,16,32,64], default=16)
    args = parser.parse_args()
    if args.command == "example":
        if not (0 <= args.offset <= 0.5 and 0 < args.spacing <= 60 and
                -120 <= args.level_db <= 0 and math.isfinite(args.phase)):
            parser.error("expected offset 0..0.5, spacing (0,60], level -120..0 dB and finite phase")
        example(args.out, args.offset, args.spacing, args.level_db, args.phase, args.padding)
        return
    args.out.mkdir(parents=True, exist_ok=True)
    if args.command in {"sensitivity", "noise"}:
        from sensitivity import noise_study, sensitivity
        (sensitivity if args.command == "sensitivity" else noise_study)(args.out)
        return
    rows = calibration()
    write_table(args.out/"isolated.csv", ["window","offset_bins","fft_factor","amplitude","bias_db"], rows)
    for row in rows:
        if row[1:3] == (0.5, 1):
            print(f"{row[0]} half-bin bias {row[-1]} dB")
    if args.command == "run":
        trial_matrix(args.out)
        grid_agreement(args.out)
        example(args.out/"example", .25, 3, -12, 90, 16)


if __name__ == "__main__":
    main()
