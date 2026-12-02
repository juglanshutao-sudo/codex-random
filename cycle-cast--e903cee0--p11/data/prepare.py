"""Reduce the original UCI Bike Sharing archive to observed hour/count pairs."""
import argparse
import csv
from datetime import date
import gzip
import io
from pathlib import Path
from zipfile import ZipFile


def prepare(archive, dest):
    text = io.StringIO(newline="")
    writer = csv.writer(text, lineterminator="\n")
    writer.writerow(("timestamp", "count"))
    with ZipFile(archive) as z, z.open("hour.csv") as source:
        for row in csv.DictReader(io.TextIOWrapper(source, encoding="utf-8")):
            day = date.fromisoformat(row["dteday"])
            writer.writerow((f"{day}T{int(row['hr']):02}:00", int(row["cnt"])))
    dest.write_bytes(gzip.compress(text.getvalue().encode(), mtime=0))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("dest", type=Path)
    args = p.parse_args()
    prepare(args.archive, args.dest)
