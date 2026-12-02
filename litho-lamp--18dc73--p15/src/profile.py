"""Normalize locked-exposure, linear-light readings to a calibration CSV."""
import argparse
import csv
import io
import math
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("readings", type=Path, help="CSV: thickness_mm,signal")
    parser.add_argument("--dark", type=float, required=True, help="blocked-light reference")
    parser.add_argument("--open", dest="open_light", type=float, required=True, help="unobstructed reference")
    args = parser.parse_args()
    try:
        if not all(map(math.isfinite,[args.dark,args.open_light])) or args.open_light <= args.dark:
            raise ValueError("open-light signal must exceed dark signal")
        with args.readings.open(newline="",encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            if reader.fieldnames != ["thickness_mm","signal"]:
                raise ValueError("expected header thickness_mm,signal")
            rows = []
            for row in reader:
                mm = float(row["thickness_mm"])
                signal = float(row["signal"])
                if None in row or not math.isfinite(mm) or mm <= 0 or not (args.dark <= signal <= args.open_light):
                    raise ValueError("invalid thickness or signal outside exposure references")
                if rows and (mm <= rows[-1][0] or signal > rows[-1][1]):
                    raise ValueError("thickness must increase and light must never increase; recheck the readings")
                rows.append((mm,signal))
        if len(rows)<2 or rows[0][1]==rows[-1][1]:
            raise ValueError("need at least two distinct readings")
        # Buffer complete output so redirects never contain a partial profile.
        out = io.StringIO()
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["thickness_mm","transmission"])
        for mm, signal in rows:
            writer.writerow([f"{mm:g}",f"{(signal-args.dark)/(args.open_light-args.dark):.12g}"])
        print(out.getvalue(),end="")
    except (OSError,TypeError,ValueError) as exc:
        parser.exit(2,f"profile: {exc}\n")

if __name__ == "__main__":
    main()
