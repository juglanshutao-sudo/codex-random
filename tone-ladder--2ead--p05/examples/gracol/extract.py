"""Extract the K-only luminance scale from ANSI CGATS/GRACoL TR 006-2007.

The local CTI3 representation uses the registered characterization values.
The generated Y-based density is derived from colorimetric reference data.
"""
import argparse
import csv
from math import log10
from pathlib import Path

HERE = Path(__file__).resolve().parent


def extract(path):
    lines = [line.strip() for line in path.read_text(encoding="ascii").splitlines()]
    fields = lines[lines.index("BEGIN_DATA_FORMAT") + 1].split()
    rows = []
    for line in lines[lines.index("BEGIN_DATA") + 1:lines.index("END_DATA")]:
        r = dict(zip(fields, line.split(), strict=True))
        if all(float(r[c]) == 0 for c in ("CMYK_C", "CMYK_M", "CMYK_Y")):
            rows.append((r["SAMPLE_ID"], r["CMYK_K"], r["XYZ_Y"]))
    return rows


def write(path, columns, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(columns)
        w.writerows(rows)


def baseline(rows):
    header = ("condition","paper","ink","screen","measurement","batch","sheet","nominal_pct","plate_pct","density_D")
    out = []
    for _, k, y in rows:
        out.append(("GRACoL-TR006-2007","US Grade 1 coated","K","as characterized",
                    "D50 2deg 0/45 white backing; derived -log10(XYZ_Y/100)",
                    "TR006-reference","characterization-only",k,k,-log10(float(y)/100)))
    write(HERE/"reference.csv",header,out)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ti3",type=Path,help="optional path to TR006.ti3, to re-extract the bundled K-only Y values")
    args=p.parse_args()
    if args.ti3:
        rows = extract(args.ti3)
        write(HERE/"black-y.csv",("sample_id","K_pct","XYZ_Y"),rows)
    else:
        with (HERE/"black-y.csv").open(encoding="utf-8") as f:
            rows = list(csv.reader(f))[1:]
    baseline(rows)
