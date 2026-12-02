"""Replay a local transcription mistake using the archived ROUTPUT excerpt."""
import argparse
from contextlib import closing
import csv
import io
from pathlib import Path
import sys

from check_workbook import check
from prepare import prepare

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import ledger as L
import vintage


def run(destination, workbook):
    if workbook is not None:
        check(workbook)
    destination.mkdir(parents=True, exist_ok=False)
    normalized = destination / "normalized"
    prepare(normalized)
    dbpath = destination / "philly.sqlite"
    L.initialize(dbpath, "billions of real dollars, seasonally adjusted", 1, "quarter", "quarter")
    with closing(L.connect(dbpath)) as db:
        for label in ["2024-Q2", "2024-Q4", "2024-Q3", "2025-Q1"]:
            source = normalized / (label + ".csv")
            name, raw = source.name, source.read_bytes()
            if label == "2024-Q4":
                rows = list(csv.reader(io.StringIO(raw.decode(), newline="")))
                original = ["ROUTPUT", "2024-Q1", "set", "23053.5"]
                if rows.count(original) != 1:
                    raise ValueError("expected the pinned ROUTPUT 2024-Q1 cell")
                rows[rows.index(original)][3] = "23035.5"
                raw = L.csv_bytes(rows[0], rows[1:])
                name = "local-transcription.csv"
            L.ingest(db, label, "full", name, raw)
        source = normalized / "2024-Q4.csv"
        L.ingest(db, "2024-Q4", "full", source.name, source.read_bytes(), replace=2)
        query = dict(key="ROUTPUT", period="2024-Q1", cutoff="2024-Q4")
        for pin in (4, 5):
            output = destination / f"trace-r{pin}.zip"
            vintage.export_trace(db, output, dict(query, revision=pin))
            result = vintage.verify(output)
            cell = result["final"]
            print(f"{output.name}: {cell['value']} from {cell['file']} line {cell['line']}, "
                  f"source revision {cell['revision']}. Replay verified.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_directory", type=Path)
    parser.add_argument("--workbook", type=Path, help="also check all 32 cells against the pinned XLSX")
    args = parser.parse_args()
    run(args.new_directory, args.workbook)
