"""Rebuild the CC BY title/decision derivative from a pinned local ASReview CSV."""
import csv
from hashlib import sha256
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from model import fingerprint, title_key

SOURCE_SHA = "07dbd5016e3295a252f2816592532f501b216b2db4c33d2e3e9404507a026e6d"


def prepare(path, output):
    if sha256(path.read_bytes()).hexdigest() != SOURCE_SHA:
        raise ValueError("source checksum differs from the published run")
    with path.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    grouped = {}
    for row in rows:
        if row["duplicate_record_id"]:
            continue
        title = row["title"].strip()
        key = fingerprint(title_key(title))
        if key in grouped and grouped[key][1] != row["label_included"]:
            raise ValueError("conflicting labels for equivalent titles")
        grouped[key] = (title, row["label_included"])
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(("key", "title", "included"))
    for key, fields in sorted(grouped.items()):
        writer.writerow((key, *fields))


if __name__ == "__main__":
    prepare(Path(sys.argv[1]), sys.stdout)
