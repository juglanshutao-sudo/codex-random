#!/usr/bin/env python3
"""Forecast file names and hard-link cohorts from uncompressed POSIX ustar."""
import argparse
import json
import os
import stat
import sys
import tarfile
from collections import defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path

BLOCK = 512
ZERO = bytes(BLOCK)
TYPES = {b"0": "file", b"\0": "file", b"1": "link", b"5": "directory"}


class PlanError(ValueError):
    """Input is outside the forecast model."""


def clean_name(name, directory=False):
    if not name or name.startswith("/") or any(not ch.isprintable() for ch in name):
        raise PlanError(f"expected a printable relative path, got {name!r}")
    if name.endswith("/") and not directory:
        raise PlanError(f"file path ends in slash: {name!r}")
    components = name.split("/")
    if ".." in components:
        raise PlanError(f"parent traversal in {name!r}")
    useful = [part for part in components if part not in ("", ".")]
    if not directory and (not useful or components[-1] == "."):
        raise PlanError(f"file path denotes a directory: {name!r}")
    return "/".join(useful) or "."


@dataclass(frozen=True)
class Entry:
    number: int
    header_offset: int
    kind: str
    name: str
    size: int
    target: str | None


def iter_entries(stream, length):
    number = 1
    while True:
        offset = stream.tell()
        header = stream.read(BLOCK)
        where = f"record {number}, byte {offset}"
        if len(header) != BLOCK:
            raise PlanError(f"{where}: missing header or two-block end marker")
        if header == ZERO:
            if stream.read(BLOCK) != ZERO:
                raise PlanError(f"{where}: missing second zero end block")
            if length % BLOCK:
                raise PlanError(f"{where}: trailing partial block")
            while chunk := stream.read(65536):
                if any(chunk):
                    raise PlanError(f"{where}: nonzero data follows end marker")
            return
        try:
            if header[257:265] != b"ustar\x0000":
                raise PlanError("expected uncompressed POSIX ustar (magic/version)")
            try:
                kind = TYPES[header[156:157]]
            except KeyError:
                raise PlanError(f"unsupported member type {header[156:157]!r}") from None
            info = tarfile.TarInfo.frombuf(header, encoding="utf-8", errors="strict")
            if info.size < 0 or (kind != "file" and info.size != 0):
                raise PlanError(f"unsupported size {info.size} for {kind}")
            name = clean_name(info.name, kind == "directory")
            target = clean_name(info.linkname) if kind == "link" else None
            if kind == "file" and header[156:157] == b"\0" and info.isdir():
                raise PlanError("legacy directory encoding")
            next_offset = offset + BLOCK + ((info.size + BLOCK - 1) // BLOCK) * BLOCK
            if next_offset > length:
                raise PlanError("truncated member payload")
        except (tarfile.HeaderError, ValueError) as error:
            raise PlanError(f"{where}: {error}") from error
        yield Entry(number, offset, kind, name, info.size, target)
        stream.seek(next_offset)
        number += 1


class Map:
    """Bindings contain creating record numbers. Origins identify logical inodes."""

    def __init__(self):
        self.entries = []
        self.rows = []
        self.bindings = {}
        self.directories = {"."}
        self.nonempty_directories = set()

    def append(self, entry):
        name = entry.name
        where = f"record {entry.number}, byte {entry.header_offset} ({name!r})"
        parents = name.split("/")[:-1]
        for depth in range(1, len(parents) + 1):
            parent = "/".join(parents[:depth])
            if parent in self.bindings:
                raise PlanError(f"{where}: file {parent!r} used as a directory")
            self.directories.add(parent)
            self.nonempty_directories.add(parent)
        previous = self.bindings.get(name)
        origin = source = None
        if entry.kind == "directory":
            if name in self.nonempty_directories:
                raise PlanError(f"{where}: cannot replace a nonempty directory under unlink-first")
            if previous is not None:
                raise PlanError(f"{where}: directory collides with an existing file")
            self.directories.add(name)
        else:
            if name in self.directories:
                raise PlanError(f"{where}: file collides with an existing directory")
            if entry.kind == "link":
                if name == entry.target:
                    raise PlanError(f"{where}: self-link outside policy")
                source = self.bindings.get(entry.target)
                if source is None:
                    raise PlanError(f"{where}: target {entry.target!r} has no earlier file binding")
                origin = self.rows[source-1]["origin"]
            else:
                origin = entry.number
            self.bindings[name] = entry.number
        row = asdict(entry)
        row.update(origin=origin, source=source, replaces=previous)
        self.entries.append(entry)
        self.rows.append(row)

    def select(self, names):
        requested = sorted({clean_name(name) for name in names})
        for name in requested:
            if name not in self.bindings:
                raise PlanError(f"no live file named {name!r}")

        # Each link points to one earlier binding. Shared chains are visited once.
        required = set()
        for name in requested:
            record = self.bindings[name]
            while record is not None and record not in required:
                required.add(record)
                record = self.rows[record-1]["source"]

        replay = {}
        members = []
        for record in sorted(required):
            row = self.rows[record-1]
            replay[row["name"]] = row["origin"]
            span = BLOCK + ((row["size"] + BLOCK - 1) // BLOCK) * BLOCK
            members.append(dict(number=record, kind=row["kind"], name=row["name"],
                                target=row["target"], source=row["source"], origin=row["origin"],
                                header_offset=row["header_offset"], span_bytes=span))
        return dict(policy="gnu-unlink-first/empty-posix", requested=requested,
                    members=members, resulting_bindings=dict(sorted(replay.items())),
                    extra_file_names=sorted(set(replay) - set(requested)),
                    payload_bytes=sum(self.entries[i-1].size for i in required))

    def report(self):
        groups = defaultdict(list)
        for name, record in sorted(self.bindings.items()):
            groups[self.rows[record-1]["origin"]].append(name)
        cohorts = []
        for origin, names in sorted(groups.items()):
            entry = self.entries[origin-1]
            cohorts.append(dict(origin=origin, source_name=entry.name, size=entry.size, names=names))
        return dict(policy="gnu-unlink-first/empty-posix", records=self.rows, cohorts=cohorts,
                    file_names=len(self.bindings), live_inodes=len(groups),
                    live_payload_bytes=sum(group["size"] for group in cohorts))


def scan(path):
    if not stat.S_ISREG(path.stat().st_mode):
        raise PlanError("input must be a seekable regular archive file")
    model = Map()
    with path.open("rb") as stream:
        for entry in iter_entries(stream, os.fstat(stream.fileno()).st_size):
            model.append(entry)
    return model


def text_report(report):
    lines = [f"Restore policy  {report['policy']}", "Member history"]
    for row in report["records"]:
        label = json.dumps(row["name"], ensure_ascii=False)
        if row["kind"] == "link":
            label += f" -> {json.dumps(row['target'], ensure_ascii=False)} (record #{row['source']})"
        if row["replaces"] is not None:
            label += f"  replaces #{row['replaces']}"
        lines.append(f"  #{row['number']} {row['kind']:9} {label}")
    lines.append("Live inode cohorts")
    for group in report["cohorts"]:
        names = ", ".join(json.dumps(name, ensure_ascii=False) for name in group["names"])
        lines.append(f"  origin #{group['origin']}  {group['size']} bytes  {names}")
    lines.append(f"{report['file_names']} file names / {report['live_inodes']} live inodes / "
                 f"{report['live_payload_bytes']} live payload bytes")
    return "\n".join(lines)


def text_selection(plan):
    lines = ["Restore selection  " + ", ".join(json.dumps(n, ensure_ascii=False) for n in plan["requested"]),
             "Required records in archive order"]
    for member in plan["members"]:
        note = f" (needs #{member['source']})" if member["source"] is not None else ""
        lines.append(f"  #{member['number']} {member['kind']:5} "
                     f"{json.dumps(member['name'], ensure_ascii=False)}{note}")
    lines.append("Additional file names created  " +
                 (", ".join(json.dumps(n, ensure_ascii=False) for n in plan["extra_file_names"]) or "none"))
    lines.append(f"{len(plan['members'])} records / {plan['payload_bytes']} payload bytes")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--json", action="store_true", help="emit a machine-readable report")
    parser.add_argument("--select", metavar="NAME", action="append",
                        help="plan the exact records needed for a live file name (repeatable)")
    args = parser.parse_args(argv)
    try:
        model = scan(args.archive)
        report = model.select(args.select) if args.select else model.report()
    except (OSError, PlanError) as error:
        print(f"tar-link-map: {error}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=True))
    else:
        print(text_selection(report) if args.select else text_report(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
