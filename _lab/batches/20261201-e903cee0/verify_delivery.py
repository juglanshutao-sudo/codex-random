"""Verify the batch release inventory and run its documented checks in isolation.

Run from any location inside a complete source checkout:
    python _lab/batches/20261201-e903cee0/verify_delivery.py [--run] [P01 P06 ...]
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def source_path(base, relative):
    path = (base / relative).resolve()
    if not path.is_relative_to(base) or not path.is_file():
        raise ValueError(f"unavailable file {relative}")
    return path


def inspect(record, run):
    slot = record["slot"]
    directory = (ROOT / record["directory"]).resolve()
    if directory.parent != ROOT:
        raise ValueError(f"{slot} project is outside the expected root")
    facts = json.loads(source_path(directory, "project.json").read_text())
    if facts["project_id"] != record["project_id"]:
        raise ValueError(f"{slot} inconsistent project identity")
    for relative, digest in record["files"].items():
        data = source_path(directory, relative).read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"{slot} changed since verification: {relative}")
    if set(record["reviews"]) != set(record["review_sha256"]):
        raise ValueError(f"{slot} review inventory is inconsistent")
    for relative, digest in record["review_sha256"].items():
        data = source_path(HERE, relative).read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"{slot} review changed since verification: {relative}")
    if run:
        with tempfile.TemporaryDirectory(prefix=f"lab-{slot}-") as temp:
            copy = Path(temp) / "project"
            # Copy only the published inventory, to catch undeclared local dependencies.
            for relative in record["files"]:
                target = copy / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(directory / relative, target)
            for command in record["commands"]:
                subprocess.run(command, cwd=copy, check=True,
                               env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    print(f'{slot}  {facts["name"]}  {len(record["files"])} verified files')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true", help="also run the recorded local tests")
    parser.add_argument("slots", nargs="*", help="default: all slots in the release inventory")
    args = parser.parse_args()
    inventory = json.loads((HERE / "delivery.json").read_text())
    records = {record["slot"]: record for record in inventory["projects"]}
    if set(records) != {f"P{i:02}" for i in range(1, 17)} or len(inventory["projects"]) != 16:
        parser.error("release inventory must contain sixteen distinct slots")
    for slot in args.slots or sorted(records):
        if slot not in records:
            parser.error(f"unknown slot {slot}")
        inspect(records[slot], args.run)


if __name__ == "__main__":
    main()
