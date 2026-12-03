"""Rebuild exact extracts from two specified BACON downloads. Run in a scratch directory."""
import argparse
import csv
import hashlib
from pathlib import Path

SOURCES = {
    "all": ("f4fb44da201350afe5e9cc11e677bde8a5a1514fe0c8482290b241777708d41b",
            "https://bacon.abes.fr/package2kbart/OPENEDITION_GLOBAL_ALLJOURNALS.txt"),
    "bundle": ("dd39ccde3538dc4e89d9fc94ef2dc77e11088b4d6fa26a4a0583740602e63299",
               "https://bacon.abes.fr/package2kbart/OPENEDITION_GLOBAL_JOURNALS-WITH-EMBARGO-PERIOD.txt"),
}
SELECT = {"rfp", "volume", "rh19", "austriaca", "midas", "aam", "histoiremesure", "ras", "ref"}


def extract(name, src, dest):
    digest, url = SOURCES[name]
    data = src.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"{name}: source has changed, expected SHA-256 {digest}")
    lines = data.splitlines(keepends=True)
    rows = csv.DictReader((x.decode("utf-8-sig").rstrip("\r\n") for x in lines), delimiter="\t")
    chosen = [1] + [i for i, row in enumerate(rows, 2) if row["title_id"] in SELECT]
    subset = b"".join(lines[i-1] for i in chosen)
    (dest / f"public-{name}.tsv").write_bytes(subset)
    print(f"{name} | {url} | {len(lines)-1} rows | {digest}")
    print(f"original lines with header: {chosen} | selected SHA-256 {hashlib.sha256(subset).hexdigest()}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("all", type=Path)
    p.add_argument("bundle", type=Path)
    p.add_argument("destination", type=Path)
    a = p.parse_args()
    for key in SOURCES:
        extract(key, getattr(a, key), a.destination)
