"""Refresh the licensed UCI projection in the current directory (network needed only here)."""
import csv
import hashlib
import io
from pathlib import Path
import urllib.request

URL = "https://archive.ics.uci.edu/ml/machine-learning-databases/abalone/abalone.data"
if __name__ == "__main__":
    with urllib.request.urlopen(URL, timeout=30) as response:
        source = response.read()
    print("UCI source SHA256", hashlib.sha256(source).hexdigest())
    records = list(csv.reader(io.StringIO(source.decode("ascii"))))
    if len(records) != 4177 or any(len(row) != 9 for row in records):
        raise ValueError("unexpected UCI dataset shape")
    path = Path(__file__).with_name("abalone_pairs.csv")
    with path.open("w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["row", "whole_weight", "viscera_weight", "rings"])
        for i, row in enumerate(records, 1):
            writer.writerow([i, row[4], row[6], row[8]])
    print("projection SHA256", hashlib.sha256(path.read_bytes()).hexdigest())
