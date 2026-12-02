"""Refit one stored injection and expose the three matched observations as CSV."""
import argparse
import csv
import json
from pathlib import Path
import sys

import numpy as np
import cadence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path(__file__).resolve().parent/"demo")
    parser.add_argument("--group", type=int, choices=range(4), default=0)
    parser.add_argument("--trial", type=int, choices=range(256), default=20)
    parser.add_argument("--scenario", choices=cadence.SCENARIOS, default="complete")
    parser.add_argument("--observations", action="store_true", help="write observation CSV to stdout")
    args = parser.parse_args()
    try:
        config = json.loads((args.data/"summary.json").read_text())
        lo, hi = config["band"]
        bins = np.arange(int(np.ceil(lo*cadence.FFT)), int(np.floor(hi*cadence.FFT))+1)
        times = {name:[] for name in cadence.DESIGNS}
        with (args.data/"schedules.csv").open() as stream:
            for row in csv.DictReader(stream):
                if int(row["group"]) == args.group:
                    times[row["schedule"]].append(int(row["tick"]))
        with np.load(args.data/"paired_inputs.npz") as inputs:
            p = f"g{args.group}_"
            f = inputs[p+"true"][args.trial]
            phase = inputs[p+"phase"][args.trial]
            noise = inputs[p+"noise"][args.trial]
            keep = inputs[p+"skip_keep"][args.trial]
        if args.scenario == "complete":
            keep[:] = True
        writer = csv.writer(sys.stdout)
        if args.observations:
            writer.writerow(["schedule","exposure","tick","keep","noise","value_if_observed"])
        else:
            writer.writerow(["group","trial","scenario","schedule","true_freq","peak_freq","recovered"])
        for name, ticks in times.items():
            t = cadence.read_times(np.diff(ticks).tolist())
            if ticks[0] != 0:
                raise ValueError("invalid schedule origin")
            values = 3 + np.cos(2*np.pi*f*t + phase) + noise
            peak, _ = cadence.detector(t, values[None, :], keep[None,:], bins)
            if args.observations:
                writer.writerows((name,i,x,int(keep[i]),noise[i],values[i] if keep[i] else "")
                                 for i,x in enumerate(t))
            else:
                writer.writerow((args.group,args.trial,args.scenario,name,f,peak[0],int(abs(peak[0]-f)<=1/cadence.T)))
    except (ValueError, OSError, KeyError, IndexError) as exc:
        parser.exit(2, f"replay: {exc}\n")


if __name__ == "__main__":
    main()
