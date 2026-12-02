"""Remove two known fixtures from a legacy Touchstone two-port measurement."""
import argparse
import csv
import json
import math
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import numpy as np

from network import PointError, recover
from touchstone import read, write


def positive(value):
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise argparse.ArgumentTypeError("must be positive and finite")
    return number


def cli():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("measured", "left", "right"):
        p.add_argument(name, type=Path, help=f"{name} .s2p file")
    for side in ("left", "right"):
        p.add_argument(f"--{side}-outer", choices=(1, 2), type=int, required=True,
                       help=f"file port on VNA side of {side} fixture")
    p.add_argument("--out", required=True, type=Path, help="new output directory")
    p.add_argument("--min-transmission", type=positive, default=1e-12, help="minimum |S21| (default 1e-12)")
    p.add_argument("--max-condition", type=positive, default=1e8, help="fixture chain condition limit (default 1e8)")
    p.add_argument("--max-residual", type=positive, default=1e-9, help="maximum absolute wave reconstruction error (default 1e-9)")
    p.add_argument("--max-noise-gain", type=positive, help="maximum local measurement-to-DUT Frobenius gain")
    return p


def run(args):
    if args.out.exists() or args.out.is_symlink():
        raise ValueError(f"output directory already exists: {args.out}")
    measured, left, right = (read(p) for p in (args.measured,args.left,args.right))
    for label, data in (("left",left),("right",right)):
        if measured.z0 != data.z0:
            raise ValueError(f"{label}: R={data.z0} differs from measured R={measured.z0}")
        if len(measured.hz) != len(data.hz):
            raise ValueError(f"{label}: frequency grid length {len(data.hz)} differs from measured {len(measured.hz)}")
        for row, (a, b) in enumerate(zip(measured.hz, data.hz), 1):
            if a != b:
                raise ValueError(f"{label}: grid point {row}: {b} Hz differs from measured {a} Hz")
    good_hz, good_s, quality = [], [], []
    for f, m, l, r in zip(measured.hz, measured.s, left.s, right.s):
        diag = {"frequency_hz": str(f), "status":"ok", "reason":""}
        if args.left_outer == 2:
            l = l[::-1,::-1]
        if args.right_outer == 1:
            r = r[::-1,::-1]
        try:
            dut = recover(m,l,r,diag,args.min_transmission,args.max_condition,args.max_residual,args.max_noise_gain)
        except (PointError, FloatingPointError, np.linalg.LinAlgError) as exc:
            diag.update(status="failed", reason=str(exc))
        else:
            good_hz.append(f)
            good_s.append(dut)
        quality.append(diag)
    nfail = len(quality)-len(good_hz)
    name = "dut-valid-only.s2p" if nfail else "dut.s2p"
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.out.parent) as tmp:
        bundle = Path(tmp)/"result"
        bundle.mkdir()
        if good_hz:
            write(bundle/name, good_hz, good_s, measured.z0)
        with (bundle/"quality.csv").open("w",newline="",encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, ["frequency_hz","status","left_cond","right_cond","method","excitation_cond","residual","noise_gain","reason"])
            writer.writeheader()
            writer.writerows(quality)
        summary = dict(total=len(quality), recovered=len(good_hz), failed=nfail,
                       dut=name if good_hz else None, z0_ohm=measured.z0,
                       left_outer=args.left_outer,right_outer=args.right_outer,
                       min_transmission=args.min_transmission,max_condition=args.max_condition,
                       max_residual=args.max_residual,max_noise_gain=args.max_noise_gain,
                       input_records={name: {"sha256": sweep.sha256, "first_hz": str(sweep.hz[0]), "last_hz": str(sweep.hz[-1]), "points": len(sweep.hz)}
                                      for name,sweep in (("measured",measured),("left",left),("right",right))},
                       inputs={k:str(getattr(args,k)) for k in ("measured","left","right")})
        (bundle/"summary.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
        os.rename(bundle, args.out)
    print(f"{len(good_hz)}/{len(quality)} points recovered; {nfail} failed; {args.out}")
    return 3 if nfail else 0


def main():
    args = cli().parse_args()
    try:
        return run(args)
    except (OSError, ValueError) as exc:
        print(f"fixture-peel: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
