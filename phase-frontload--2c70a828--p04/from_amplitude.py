"""Read bin,amplitude CSV and export same-order tap estimates without known roots."""
import argparse
import csv
import sys
from pathlib import Path
from fir import reconstruct, root_metrics

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file",type=Path)
    parser.add_argument("--length",type=int,required=True)
    parser.add_argument("--floor",type=float,default=0.)
    args = parser.parse_args()
    try:
        with args.file.open(newline="") as source:
            samples = list(csv.DictReader(source))
        if any(int(row['bin']) != i for i,row in enumerate(samples)):
            raise ValueError("bin column must contain consecutive indices starting at 0")
        if not 0 < args.length <= len(samples):
            raise ValueError("tap count must be between 1 and grid length")
        taps = reconstruct([float(row['amplitude']) for row in samples],args.floor)
        diagnostics = root_metrics(taps[:args.length])
        print(f"truncated FIR: max root radius {diagnostics['max_root_radius']:.12g} "
              f"({diagnostics['root_status']})", file=sys.stderr)
        writer = csv.writer(sys.stdout)
        writer.writerow(["k","recovered"])
        writer.writerows(enumerate(taps[:args.length]))
    except (OSError, KeyError, ValueError) as exc:
        parser.exit(2,f"from_amplitude: {exc}\n")

if __name__ == "__main__":
    main()
