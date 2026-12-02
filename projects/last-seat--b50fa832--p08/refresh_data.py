"""Re-extract the two reference CSVs from checksum-pinned Census PDFs."""
import argparse
import csv
import hashlib
from pathlib import Path
import re
import subprocess

PDFS = (
    ("apportionment-2020-table01", "7775e3533e03f914af2ddffc63615194a2cdaf71d01336959743c47a9e8150bc",
     r"^([A-Za-z ]+?)\s+([\d,]+)\s+(\d+)\s+[-\d]+\s*$",
     "census2020", ("state", "population", "seats"), 50),
    ("2020PriorityValues", "2e43a0eb28dd375fa76788e68c531745fa7d6cc33a2566c0915c439d1fc51fad",
     r"^([A-Za-z ]+?)\s+(\d+)\s+(\d+)\s+(\d+\.\d+)\s*$",
     "published_priorities", ("state", "house_rank", "state_seat", "priority"), 395),
)


def extract(source, output):
    tables = []
    for stem, digest, pattern, name, header, expected_rows in PDFS:
        path = source / (stem + ".pdf")
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"checksum mismatch for {path}")
        raw = subprocess.check_output(["pdftotext", "-layout", str(path), "-"], text=True)
        rows = [tuple(cell.strip().replace(",", "") for cell in m.groups())
                for line in raw.splitlines() if (m := re.fullmatch(pattern, line))]
        if len(rows) != expected_rows:
            raise ValueError(f"{path}: expected {expected_rows} rows, saw {len(rows)}")
        tables.append((name, header, rows))
    output.mkdir(exist_ok=True, parents=True)
    for name, header, rows in tables:
        with (output / (name + ".csv")).open("w", newline="") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(header)
            writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf_directory", type=Path)
    parser.add_argument("--out", type=Path, default=Path("data"))
    args = parser.parse_args()
    extract(args.pdf_directory, args.out)
