#!/usr/bin/env python3
"""Prepare per-shot ASC CDL sidecars and their ordered transfer manifest."""
import argparse
import csv
import ctypes
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile

from cdl import ParcelError, read_collection

MAX_SOURCE = 16 * 1024 * 1024
SHOT = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,95}\Z")
DEVICES = {"CON", "PRN", "AUX", "NUL"} | {f"{prefix}{i}" for prefix in ("COM", "LPT") for i in range(1, 10)}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def source(path):
    with path.open("rb") as stream:
        data = stream.read(MAX_SOURCE + 1)
    if len(data) > MAX_SOURCE:
        raise ParcelError(f"{path}: exceeds 16 MiB input limit")
    return data


def assignments(data):
    try:
        decoded = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ParcelError(f"expected UTF-8 CSV at byte {exc.start}") from None
    rows = csv.reader(io.StringIO(decoded, newline=""), strict=True)
    if next(rows, None) != ["shot", "grade_id"]:
        raise ParcelError("expected CSV header shot,grade_id")
    seen = {}
    for row in rows:
        if len(row) != 2:
            raise ParcelError(f"CSV line {rows.line_num}: expected 2 fields, found {len(row)}")
        shot, grade_id = row
        if not SHOT.fullmatch(shot) or shot.upper() in DEVICES:
            raise ParcelError(f"CSV line {rows.line_num}: invalid portable shot name {shot!r}")
        folded = shot.casefold()
        if folded in seen:
            raise ParcelError(f"CSV line {rows.line_num}: {shot!r} collides with shot from line {seen[folded]}")
        seen[folded] = rows.line_num
        yield rows.line_num, shot, grade_id
    if not seen:
        raise ParcelError("CSV contains no shots")


def prepare(shots_path, ccc_path):
    shots_data, ccc_data = source(shots_path), source(ccc_path)
    try:
        collection = read_collection(ccc_data)
    except (ParcelError, RecursionError) as exc:
        raise ParcelError(f"{ccc_path}: {exc}") from None
    entries = []
    try:
        for line, shot, grade_id in assignments(shots_data):
            try:
                grade = collection.select(grade_id)
            except ParcelError as exc:
                raise ParcelError(f"CSV line {line}, shot {shot!r}: {exc}") from None
            entries.append({"shot": shot, "grade_id": grade_id, "file": shot + ".cc",
                            "values": grade.values, "sha256": digest(grade.xml)})
    except (ParcelError, csv.Error) as exc:
        raise ParcelError(f"{shots_path}: {exc}") from None
    manifest = {
        "format": "grade-parcel/1",
        "sources": {"shots_csv": {"name": shots_path.name, "sha256": digest(shots_data)},
                    "collection_ccc": {"name": ccc_path.name, "sha256": digest(ccc_data)}},
        "collection_metadata_xml": collection.metadata,
        "assignments": entries,
    }
    return manifest, collection


def publish_directory(stage, destination):
    """Publish in one same-filesystem operation with no-replace semantics."""
    if os.name == "nt":
        os.rename(stage, destination)
        return
    libc = ctypes.CDLL(None, use_errno=True)
    old, new = os.fsencode(stage), os.fsencode(destination)
    if sys.platform.startswith("linux") and hasattr(libc, "renameat2"):
        result = libc.renameat2(-100, old, -100, new, 1)  # AT_FDCWD, RENAME_NOREPLACE
    elif sys.platform == "darwin" and hasattr(libc, "renamex_np"):
        result = libc.renamex_np(old, new, 4)  # RENAME_EXCL
    else:
        raise ParcelError("filesystem platform lacks an atomic no-replace directory rename")
    if result:
        err = ctypes.get_errno()
        raise OSError(err, os.strerror(err), destination)


def manifest_text(manifest):
    return json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"


def package(destination, manifest, collection):
    if os.path.lexists(destination):
        raise ParcelError(f"destination already exists: {destination}")
    stage = Path(tempfile.mkdtemp(prefix=".grade-parcel-", dir=destination.parent))
    try:
        for entry in manifest["assignments"]:
            (stage / entry["file"]).write_bytes(collection.select(entry["grade_id"]).xml)
        (stage / "manifest.json").write_bytes(manifest_text(manifest).encode())
        publish_directory(stage, destination)
    finally:
        if stage.exists():
            shutil.rmtree(stage)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    audit = sub.add_parser("audit", help="resolve and validate without writing")
    pack = sub.add_parser("pack", help="publish a new handoff directory")
    for cmd in (audit, pack):
        cmd.add_argument("shots", type=Path, help="ordered UTF-8 shot,grade_id CSV")
        cmd.add_argument("collection", type=Path, help="ASC CDL .ccc XML")
    audit.add_argument("--json", action="store_true", help="print the exact proposed manifest")
    pack.add_argument("destination", type=Path, help="new directory in an existing parent")
    args = parser.parse_args(argv)
    try:
        manifest, collection = prepare(args.shots, args.collection)
        rows = manifest["assignments"]
        if args.command == "pack":
            package(args.destination, manifest, collection)
            print(f"Published {len(rows)} sidecars and manifest.json to {args.destination}")
        elif args.json:
            sys.stdout.write(manifest_text(manifest))
        else:
            print("SHOT\tGRADE ID\tSIDECAR")
            for row in rows:
                print(f"{row['shot']}\t{row['grade_id']}\t{row['file']}")
            print(f"{len(rows)} shots, {len({r['grade_id'] for r in rows})} assigned grades")
        return 0
    except (ParcelError, OSError) as exc:
        print(f"grade-parcel: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
