"""Validate this batch's committed files, external review paths and catalog rows."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

BATCH = "20261201-cedar9ac7"


def blob(ref, path):
    return subprocess.check_output(["git", "show", f"{ref}:{path}"])


def verify(ref, count):
    rows = json.loads(blob(ref, "_lab/catalog/projects.json"))
    batch = [row for row in rows if row.get("batch_id") == BATCH]
    if len(batch) != count:
        raise ValueError(f"found {len(batch)} Cedar records, expected {count}")
    slots = set()
    for row in batch:
        source = blob(ref, row["source"])
        meta = json.loads(source)
        slot = meta["slot"]
        if slot in slots or meta["project_id"] != f"{BATCH}-{slot}":
            raise ValueError(f"invalid or repeated slot {slot}")
        slots.add(slot)
        if hashlib.sha256(source).hexdigest() != row["source_sha256"]:
            raise ValueError(f"stale index for {slot}")
        reviewers = meta["reviews"]
        minimum = 3 if meta["research"] else 1
        if len(set(reviewers)) != len(reviewers) or len(reviewers) < minimum:
            raise ValueError(f"missing reviews for {slot}")
        for name in ["README.md", meta["demo"], *reviewers]:
            path = Path(name)
            if path.is_absolute() or ".." in path.parts:
                raise ValueError(f"unexpected evidence path {name}")
            if not blob(ref, f'{row["path"]}/{name}'):
                raise ValueError(f"empty evidence for {slot}: {name}")
        print(f'{slot} {meta["title"]} | {len(reviewers)} review records')
    print(f"{len(slots)} catalog rows with matching content hashes and accessible evidence.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ref", nargs="?", default="HEAD")
    parser.add_argument("--count", type=int, default=16)
    args = parser.parse_args()
    verify(args.ref, args.count)
