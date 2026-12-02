"""Recreate the checked-in Aquarium rows from the pinned MassDOT archive."""

import argparse
import csv
import hashlib
import io
import zipfile
from pathlib import Path

SOURCE_SHA256 = "46b79f098eae9ae8ee3140a23ae85252a6ab8c3cb9263c1facb468db840da080"


def extract(archive, target):
    if hashlib.sha256(archive.read_bytes()).hexdigest() != SOURCE_SHA256:
        raise ValueError(
            "archive digest differs from the published artifact used for this extract"
        )
    target.mkdir(exist_ok=True, parents=True)
    with zipfile.ZipFile(archive) as zipped:

        def records(name):
            with zipped.open(name + ".txt") as raw:
                return list(
                    csv.DictReader(
                        io.TextIOWrapper(raw, encoding="utf-8-sig", newline="")
                    )
                )

        stops = records("stops")
        ids = {"place-aqucl"}
        for _ in range(2):
            ids.update([r["stop_id"] for r in stops if r["parent_station"] in ids])
        stops = [r for r in stops if r["stop_id"] in ids]
        edges = [
            r
            for r in records("pathways")
            if r["from_stop_id"] in ids or r["to_stop_id"] in ids
        ]
        assert all(r["from_stop_id"] in ids and r["to_stop_id"] in ids for r in edges)
        levels = [
            r
            for r in records("levels")
            if r["level_id"] in {s["level_id"] for s in stops}
        ]
        for name, selected in [
            ("stops", stops),
            ("pathways", edges),
            ("levels", levels),
        ]:
            with (target / (name + ".txt")).open(
                "w", newline="", encoding="utf-8"
            ) as output:
                rows = csv.DictWriter(
                    output, fieldnames=list(selected[0]), lineterminator="\n"
                )
                rows.writeheader()
                rows.writerows(selected)
            print(name, len(selected))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("target", type=Path)
    args = parser.parse_args()
    extract(args.archive, args.target)
