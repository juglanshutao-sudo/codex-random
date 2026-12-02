"""Check both CLI placements against pyembroidery 1.5.1 raw positions on each real DST."""
import csv
from decimal import Decimal
from pathlib import Path
import subprocess
import sys
import tempfile

from compare_reader import DstReader, RawSink, ROOT


def compare(path):
    coordinates = RawSink()
    with path.open("rb") as stream:
        stream.seek(512)
        DstReader.dst_read_stitches(stream, coordinates)
    x = [0] + [p[1] for p in coordinates.points]
    y = [0] + [p[2] for p in coordinates.points]
    translations = {"origin": (0, 0), "bounds-center": (-min(x)-max(x), -min(y)-max(y))}
    for mode, (dx20, dy20) in translations.items():
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)/"run"
            proc = subprocess.run([sys.executable, "-B", str(ROOT/"preflight.py"), str(path),
                                   "--hoop", "50", "50", "--anchor", mode, "--out", str(out)],
                                  capture_output=True, text=True)
            if proc.returncode not in (0, 1):
                raise ValueError(proc.stderr)
            with (out/"records.csv").open() as stream:
                rows = csv.DictReader(stream)
                for n, (row, expected) in enumerate(zip(rows, coordinates.points, strict=True), 1):
                    kind, raw_x, raw_y = expected
                    end_x = Decimal(row["to_x_mm"])*20
                    end_y = Decimal(row["to_y_mm"])*20
                    if (row["command"], end_x, end_y) != (kind, raw_x*2+dx20, raw_y*2+dy20):
                        raise ValueError(f"{mode}: record {n} differs")
            minimum = min(500+2*min(x)+dx20, 500-2*max(x)-dx20,
                          500+2*min(y)+dy20, 500-2*max(y)-dy20)
            if proc.returncode != int(minimum < 0):
                raise ValueError(f"{mode}: incorrect exit status")
        print(f"{path.name} {mode}: {len(coordinates.points)} CSV endpoints match, "
              f"origin ({dx20/20:g}, {dy20/20:g}) mm, min clearance {minimum/20:+g} mm, exit {proc.returncode}")


if __name__ == "__main__":
    for filename in ("Star.DST", "Embroidermodder.DST", "shamrockin.dst"):
        compare(ROOT/"examples"/filename)
