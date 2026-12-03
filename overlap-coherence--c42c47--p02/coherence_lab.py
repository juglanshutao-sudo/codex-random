"""Command line interface for the coherence calibration lab."""
import argparse
import csv
import json
from pathlib import Path
import sys
import numpy as np
from spectral import Setup, coherence, segment_fft
from study import conditions, experiment, figure


def geometry(p, include_n):
    if include_n:
        p.add_argument("--n", type=int, default=256)
    p.add_argument("--length", type=int, default=64)
    p.add_argument("--hop", type=int, default=16)
    p.add_argument("--bin", type=int, default=8)
    p.add_argument("--window", choices=["hann","boxcar","hamming"], default="hann")
    p.add_argument("--alpha", type=float, default=.05)


def main():
    parser = argparse.ArgumentParser(description="Single-frequency Welch coherence calibration")
    sub = parser.add_subparsers(dest="command", required=True)
    full = sub.add_parser("study", help="reproduce the complete 11-condition protocol")
    one = sub.add_parser("simulate", help="run one custom experimental condition")
    geometry(one, True)
    one.add_argument("--phi", type=float, default=0)
    one.add_argument("--coupling", type=float, default=0)
    for p in (full, one):
        p.add_argument("--out", type=Path, required=True, help="new directory")
        p.add_argument("--trials", type=int, default=4096)
        p.add_argument("--seed", type=int, default=421202)
    read = sub.add_parser("measure", help="measure headerless two-column numeric CSV")
    read.add_argument("csv", type=Path)
    read.add_argument("--fs", type=float, default=1, help="sampling rate in Hz")
    read.add_argument("--segments", type=Path, help="new per-segment coefficient CSV")
    read.add_argument("--null-phi", type=float, help="calibrate against two independent stationary Gaussian AR(1) channels of this known phi")
    read.add_argument("--cal-trials", type=int, default=4095)
    read.add_argument("--cal-seed", type=int, default=421301)
    geometry(read, False)
    args = parser.parse_args()
    try:
        if args.command == "study":
            rows = experiment(args.out, conditions(), args.trials, args.seed)
            figure(rows, args.out/"calibration.png")
        elif args.command == "simulate":
            setup = Setup(args.n, args.length, args.hop, args.bin, args.window, args.alpha)
            if not abs(args.phi)<1 or not 0 <= args.coupling <= 1:
                raise ValueError("require |phi| < 1 and 0 <= coupling <= 1")
            rows = experiment(args.out, [("custom",setup,args.phi,args.coupling)], args.trials, args.seed)
        else:
            data = np.loadtxt(args.csv, delimiter=",", ndmin=2)
            if data.shape[1] != 2 or not np.isfinite(args.fs) or args.fs <= 0:
                raise ValueError("require two numeric columns and finite positive sampling rate")
            s = Setup(len(data), args.length, args.hop, args.bin, args.window, args.alpha)
            z = segment_fft(data.T, s)
            selected = float(coherence(z)[s.bin])
            if not np.isfinite(selected):
                raise ValueError("zero energy or below numerical resolution at selected frequency; coherence undefined")
            keff, a, b = s.thresholds()
            model = {}
            if args.null_phi is not None:
                from calibration import empirical_cutoff, values
                if args.cal_trials < 1 or args.cal_seed < 0 or not abs(args.null_phi) < 1:
                    raise ValueError("invalid calibration count, seed or AR coefficient")
                # Check rank feasibility before fitting a null distribution.
                if np.ceil((args.cal_trials+1)*(1-s.alpha)) > args.cal_trials:
                    raise ValueError("too few calibration trials for this alpha")
                null = values(s,[s.bin],args.null_phi,0.,args.cal_trials,args.cal_seed)[0]
                threshold, rank = empirical_cutoff(null,s.alpha)
                model = dict(null_phi=args.null_phi, calibration_trials=len(null),
                             calibration_seed=args.cal_seed, calibration_rank=rank,
                             threshold_model=threshold, reject_model=selected>threshold,
                             monte_carlo_p=(1+int((null>=selected).sum()))/(len(null)+1))
            if args.segments:
                with args.segments.open("x", newline="") as f:
                    w = csv.writer(f)
                    w.writerow(["start","x_re","x_im","y_re","y_im"])
                    for j, (x,y) in enumerate(z[:,:,s.bin].T):
                        w.writerow([j*s.hop,x.real,x.imag,y.real,y.imag])
            print(json.dumps(dict(frequency_hz=s.bin*args.fs/s.length, bin=s.bin, k=s.k,
                         k_effective=keff, white_bin_impropriety=s.white_impropriety(), discarded_tail=(s.n-s.length)%s.hop, msc=selected,
                         threshold_K=a, threshold_effective=b, reject_K=selected>a,
                         reject_effective=selected>b, alpha=s.alpha,
                         normalization_peak_per_channel=np.max(abs(data[:s.used_samples]),axis=0).tolist(), **model), indent=2))
            return
        for row in rows:
            print(f"{row['case']:16} {row['baseline_count']:5} / {row['trials']}     {row['effective_count']:5} / {row['trials']}     {row['calibration']}")
    except (OSError, ValueError) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    main()
