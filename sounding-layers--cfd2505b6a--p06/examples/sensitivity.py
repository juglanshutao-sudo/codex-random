"""Compare the two published Fairbanks records with fixed warming thresholds."""
import csv
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = [("strict", None, None), ("flat_only", 100, 0), ("depth_85", 85, .5),
            ("depth_86", 86, .5), ("drop_0.1", 100, .1), ("drop_0.2", 100, .2),
            ("thin_default", 100, .5), ("depth_180", 180, .5)]


def main():
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["scenario", "depth_exclusive_m", "drop_inclusive_c", "hour_utc", "layers",
                     "surface_base_to_top_m", "surface_net_rise_c", "accepted_interlayers_in_output",
                     "source_line_ranges"])
    for scenario, depth, drop in SETTINGS:
        args = [sys.executable, str(ROOT / "sounding.py"), "--format", "json"]
        if depth is not None:
            args.extend(["--merge-thin", "--interlayer-depth", str(depth), "--interlayer-drop", str(drop)])
        reports = json.loads(subprocess.check_output(args, text=True))
        for report in reports:
            layers = report["layers"]
            surface = next(layer for layer in layers if layer["surface"])
            bridges = [b for layer in layers for b in layer.get("interlayers", [])]
            lines = "|".join(f"{b['first_line']}-{b['last_line']}" for b in bridges)
            writer.writerow([scenario, depth, drop, report["hour"], len(layers),
                             f"{surface['base_m']}-{surface['top_m']}", surface["rise_c"], len(bridges), lines])


if __name__ == "__main__":
    main()
