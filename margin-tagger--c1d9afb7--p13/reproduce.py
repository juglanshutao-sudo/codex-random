"""Offline replication through the public CLI. The demo reviews are supplied by the author."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def cli(*args):
    subprocess.run([sys.executable, str(ROOT/"tagger.py"), *map(str,args)], check=True)


def check_data():
    for line in (ROOT/"data/SHA256SUMS").read_text().splitlines():
        expected, name = line.split("  ")
        path = ROOT/"data"/name
        data = gzip.decompress(path.with_suffix(".conllu.gz").read_bytes()) if name.endswith(".conllu") else path.read_bytes()
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError(f"vendored file digest mismatch: {name}")


def fill_example_sheet(sheet, reviewed, labels):
    with sheet.open(encoding="utf8", newline="") as src, reviewed.open("w", encoding="utf8", newline="") as dst:
        dst.write(src.readline())
        rows = csv.reader(src, delimiter="\t")
        writer = csv.writer(dst, delimiter="\t", lineterminator="\n")
        writer.writerow(next(rows))
        for row in rows:
            row[4] = labels[int(row[0])-1].split()[int(row[1])-1]
            writer.writerow(row)


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ValueError("choose an empty output directory for replication")
    check_data()
    training = ROOT/"data/en_atis-ud-train.conllu.gz"
    test = ROOT/"data/en_atis-ud-test.conllu.gz"
    inquiry = ROOT/"examples/inquiry.txt"
    model = out/"model.json.gz"
    sheet = out/"predictions.tsv"
    reviewed = out/"decisions.tsv"
    export = out/"reviewed.conllu"
    cli("train", training, "-o", model)
    cli("evaluate", model, test, "-o", out/"v1-test.json")
    cli("tag", model, inquiry, "-o", sheet)
    cli("queue", model, inquiry, "--limit", 5, "-o", out/"queue.tsv")
    labels = (ROOT/"examples/reviewer-upos.txt").read_text().splitlines()
    fill_example_sheet(sheet, reviewed, labels)
    cli("review", model, inquiry, reviewed, "-o", export)
    priority = out/"priority.tsv"
    decisions = out/"priority-decisions.tsv"
    cli("queue", model, inquiry, "--limit", 2, "--worksheet", "-o", priority)
    fill_example_sheet(priority, decisions, labels)
    cli("review", model, inquiry, decisions, "-o", out/"priority-partial.conllu")
    cli("evaluate", model, test, "--review-budget", 100, "-o", out/"v3-budget100.json")
    cli("train", training, export, "-o", out/"retrained.json.gz")
    report = json.loads((out/"v1-test.json").read_text())
    print(f"Holdout: {report['overall']['model_correct']}/{report['overall']['n']}. "
          f"Reviewed corrections: {export.read_text().count('Review=Corrected')}. Outputs: {out}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    try:
        run(args.output)
    except (ValueError, OSError) as err:
        p.exit(2, f"error: {err}\n")
