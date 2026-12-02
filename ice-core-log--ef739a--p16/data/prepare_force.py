"""Recreate the attributed FORCE sample, using Python's standard library."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import zipfile

ARCHIVE_SHA = "042ef1d473100dc12768cae7107a8cead071a394f137af3bc1ddaf8a5d1b8dda"
FEATURES = ["GR", "RHOB", "NPHI", "DTC", "RDEP"]
TARGET = "FORCE_2020_LITHOFACIES_LITHOLOGY"
NAMES = {30000:"Sandstone", 65030:"Sandstone/Shale", 65000:"Shale", 80000:"Marl",
         74000:"Dolomite", 70000:"Limestone", 70032:"Chalk", 88000:"Halite",
         86000:"Anhydrite", 99000:"Tuff", 90000:"Coal", 93000:"Basement"}


def read_well(stream):
    curves = []
    section = ""
    position = 0
    for line in io.TextIOWrapper(stream, encoding="latin1"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("~"):
            section = line.lower()
        elif section.startswith("~well") and line.split(".")[0].strip() == "NULL":
            null = float(line.split(".", 1)[1].split(":")[0])
        elif section.startswith("~curve"):
            curves.append(line.split(".")[0].strip())
        elif section.startswith("~ascii"):
            position += 1
            if (position - 1) % 20:
                continue
            values = dict(zip(curves, line.split(), strict=True))
            def read(name):
                raw = values.get(name)
                return raw if raw is not None and float(raw) != null else ""
            label = read(TARGET)
            logs = [read(name) for name in FEATURES]
            if label and any(logs):
                yield [read("DEPT"), NAMES[int(float(label))], *logs]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("outdir", type=Path)
    args = parser.parse_args()
    if hashlib.sha256(args.archive.read_bytes()).hexdigest() != ARCHIVE_SHA:
        parser.exit(2, "Archive SHA-256 differs from Zenodo record 4351156.\n")
    args.outdir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(args.archive) as archive:
        members = sorted(n for n in archive.namelist() if n.lower().endswith(".las"))[:10]
        names = [Path(n).stem.replace("_", "/") for n in members]
        with (args.outdir / "force.csv").open("w", newline="", encoding="utf-8") as output:
            writer = csv.writer(output, lineterminator="\n")
            writer.writerow(["Well Name", "Depth", "Facies", *FEATURES])
            for name, member in zip(names, members):
                with archive.open(member) as stream:
                    writer.writerows([name, *row] for row in read_well(stream))
    split = {role:[names[i] for i in indices] for role, indices in
             {"train":[0,1,3,4,6,7], "validation":[2,5], "test":[8,9]}.items()}
    (args.outdir / "split.json").write_text(json.dumps(split, indent=2) + "\n")


if __name__ == "__main__":
    main()
