"""Convert the 32-cell archived excerpt to four complete snapshots of the excerpt."""
import csv
import re
import sys
from pathlib import Path

def prepare(destination):
    destination.mkdir(parents=True, exist_ok=True)
    releases = {}
    with Path(__file__).with_name("excerpt.csv").open(newline="") as f:
        for row in csv.DictReader(f):
            vintage = re.fullmatch(r"ROUTPUT([0-9]{2})Q([1-4])", row["vintage_quarter"])
            label = f"20{vintage[1]}-Q{vintage[2]}"
            level = row["level"]
            releases.setdefault(label, []).append([row["series"], row["observation_quarter"].replace(":", "-"),
                                                   "null" if level == "#N/A" else "set",
                                                   "" if level == "#N/A" else level])
    for label, rows in sorted(releases.items()):
        with (destination / (label+".csv")).open("x", newline="") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(["key","period","op","value"])
            writer.writerows(rows)

if __name__ == "__main__":
    prepare(Path(sys.argv[1]))
