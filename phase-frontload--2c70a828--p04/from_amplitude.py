"""Read bin,amplitude CSV and export same-order tap estimates without known roots."""
import argparse
import csv
import sys
from pathlib import Path
from fir import reconstruct, root_metrics
from spectral_factor import three_tap

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file",type=Path)
    parser.add_argument("--length",type=int,required=True)
    parser.add_argument("--method",choices=["cepstrum","three-tap"],default="cepstrum")
    parser.add_argument("--floor",type=float,default=0.)
    args = parser.parse_args()
    try:
        with args.file.open(newline="") as source:
            samples = list(csv.DictReader(source))
        if any(int(row['bin']) != i for i,row in enumerate(samples)):
            raise ValueError("bin column must contain consecutive indices starting at 0")
        if not 0 < args.length <= len(samples):
            raise ValueError("tap count must be between 1 and grid length")
        mag = [float(row['amplitude']) for row in samples]
        if args.method == "three-tap":
            if args.length != 3 or args.floor != 0:
                raise ValueError("three-tap requires length=3 and clean, unclipped amplitudes (floor=0)")
            taps, metrics = three_tap(mag)
            print(f"three-tap relative grid residual {metrics['algebraic_grid_residual']:.6g}", file=sys.stderr)
        else:
            taps = reconstruct(mag,args.floor)
        diagnostics = root_metrics(taps[:args.length])
        print(f"estimated FIR: max root radius {diagnostics['max_root_radius']:.12g} "
              f"({diagnostics['root_status']})", file=sys.stderr)
        writer = csv.writer(sys.stdout)
        writer.writerow(["k","recovered"])
        writer.writerows(enumerate(taps[:args.length]))
    except (OSError, KeyError, ValueError) as exc:
        parser.exit(2,f"from_amplitude: {exc}\n")

if __name__ == "__main__":
    main()
