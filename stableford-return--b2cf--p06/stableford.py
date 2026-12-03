#!/usr/bin/env python3
"""Reconcile one 18-hole individual Stableford round, using its agreed playing handicaps."""
import argparse
import csv
from collections import Counter
from dataclasses import dataclass
import hashlib
import io
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from zipfile import BadZipFile, ZipFile, ZipInfo

COURSE = "hole par si target".split()
CARD = "player handicap phase hole score reported".split()
DETAIL = "player handicap phase hole par si target allowance raw state gross net points reported delta flag course_line card_line".split()
SUMMARY = "player handicap phase scored_holes known_out known_in known_points unresolved differences return_points".split()
INPUT_NAMES = ("course.csv", "cards.csv")
TABLE_NAMES = ("holes.csv", "summary.csv", "issues.csv")
MEMBERS = (*INPUT_NAMES, *TABLE_NAMES, "manifest.json")
LIMIT = 16 * 1024 * 1024


class DataError(ValueError):
    pass


def table(data, columns, label):
    reader = csv.reader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    if next(reader, None) != columns:
        raise DataError(f"{label}: expected header {','.join(columns)}")
    for values in reader:
        where = f"{label} line {reader.line_num}"
        if len(values) != len(columns):
            raise DataError(f"{where}: expected {len(columns)} fields, found {len(values)}")
        yield reader.line_num, dict(zip(columns, (v.strip() for v in values))), where


def number(token, name, where, minimum=0, maximum=None):
    if not re.fullmatch(r"[0-9]{1,8}", token):
        raise DataError(f"{where}: {name} must be an unsigned integer (1–8 digits), got {token!r}")
    value = int(token)
    if value < minimum or (maximum is not None and value > maximum):
        raise DataError(f"{where}: {name} out of range: {value}")
    return value


def allocation(handicap, si):
    full, extra = divmod(abs(handicap), 18)
    if handicap < 0:
        return -(full + (si > 18 - extra))
    return full + (si <= extra)


@dataclass(frozen=True)
class Hole:
    par: int
    si: int
    target: int
    line: int


@dataclass(frozen=True)
class Entry:
    raw: str
    reported: int | None
    line: int


def parse_course(data):
    holes = {}
    indices = set()
    for line, row, where in table(data, COURSE, "course.csv"):
        hole = number(row["hole"], "hole", where, 1, 18)
        par = number(row["par"], "par", where, 1)
        si = number(row["si"], "si", where, 1, 18)
        if hole in holes or si in indices:
            raise DataError(f"{where}: repeated hole {hole} or SI {si}")
        indices.add(si)
        target = number(row["target"], "target", where, 1) if row["target"] else par
        holes[hole] = Hole(par, si, target, line)
    if len(holes) != 18:
        raise DataError(f"course.csv: missing holes {sorted(set(range(1,19)) - holes.keys())}")
    return holes


def parse_cards(data):
    players = {}
    entries = {}
    for line, row, where in table(data, CARD, "cards.csv"):
        player = row["player"]
        if not re.fullmatch(r"[^\W_][\w. -]{0,79}", player):
            raise DataError(f"{where}: player ID must start with a letter/digit; use letters, digits, spaces, _, - or .")
        phase = row["phase"]
        if phase not in ("open", "returned"):
            raise DataError(f"{where}: phase must be open or returned")
        token = row["handicap"]
        gives_back = token.startswith("+")
        handicap = number(token[1:] if gives_back else token, "playing handicap", where)
        handicap *= -1 if gives_back else 1
        if players.setdefault(player, (handicap, phase)) != (handicap, phase):
            raise DataError(f"{where}: inconsistent handicap or phase for {player}")
        if len(players) > 1000:
            raise DataError("at most 1,000 player IDs per packet; split the field")
        hole = number(row["hole"], "hole", where, 1, 18)
        key = player, hole
        if key in entries:
            raise DataError(f"{where}: duplicate entry for {player} hole {hole}")
        raw = row["score"]
        if raw not in ("", "PU"):
            number(raw, "gross strokes (or PU for pickup)", where, 1)
        reported = number(row["reported"], "reported points", where) if row["reported"] else None
        entries[key] = Entry(raw, reported, line)
    if not players:
        raise DataError("cards.csv: no players")
    return players, entries


def assess(entry, phase, allowance, target):
    """Return state, gross, net, committee points, and any unresolved issue."""
    if entry is None:
        return "absent", None, None, None, "missing-row"
    if entry.raw == "PU":
        return "pickup", None, None, 0, ""
    if not entry.raw:
        if phase == "open":
            return "pending", None, None, None, "await-score"
        if entry.reported:
            return "returned-blank", None, None, None, "points-without-gross"
        return "returned-blank", None, None, 0, ""
    gross = int(entry.raw)
    net = gross - allowance
    if target - net > 4:
        return "holed", gross, net, None, "outside-published-table"
    return "holed", gross, net, max(0, 2 + target - net), ""


def reconcile(course, cards):
    holes = parse_course(course)
    players, entries = parse_cards(cards)
    details, summaries = [], []
    for player, (hcp, phase) in sorted(players.items()):
        label = f"+{abs(hcp)}" if hcp < 0 else str(hcp)
        flags = Counter()
        totals = [0, 0]
        known = 0
        for n in range(1, 19):
            hole = holes[n]
            entry = entries.get((player, n))
            received = allocation(hcp, hole.si)
            state, gross, net, points, flag = assess(entry, phase, received, hole.target)
            claimed = entry.reported if entry else None
            delta = points - claimed if points is not None and claimed is not None else None
            if delta:
                flag = "points-differ"
            if flag:
                flags[flag] += 1
            if points is not None:
                known += 1
                totals[(n-1)//9] += points
            values = [player, label, phase, n, hole.par, hole.si, hole.target, received,
                      entry.raw if entry else "", state, gross, net, points, claimed, delta,
                      flag, hole.line, entry.line if entry else None]
            details.append(dict(zip(DETAIL, values)))
        returned = sum(totals) if phase == "returned" and known == 18 else None
        values = [player, label, phase, known, *totals, sum(totals), 18-known,
                  flags["points-differ"], returned]
        summaries.append(dict(zip(SUMMARY, values)))
    return details, summaries


def csv_bytes(rows, columns):
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue().encode("utf-8")


def package(course, cards):
    details, summaries = reconcile(course, cards)
    files = {"course.csv": course, "cards.csv": cards, "holes.csv": csv_bytes(details, DETAIL),
             "summary.csv": csv_bytes(summaries, SUMMARY),
             "issues.csv": csv_bytes((r for r in details if r["flag"]), DETAIL)}
    manifest = {"format": "stableford-return/1", "sha256": {
        name: hashlib.sha256(content).hexdigest() for name, content in files.items()}}
    files["manifest.json"] = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
    if any(len(value) > LIMIT for value in files.values()):
        raise DataError("packet exceeds the 16 MiB per-member limit; split this field into groups")
    return files


def read_input(path):
    with path.open("rb") as source:
        data = source.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise DataError(f"{path}: exceeds 16 MiB")
    return data


def reopen(path):
    with ZipFile(path) as archive:
        if sorted(archive.namelist()) != sorted(MEMBERS):
            raise DataError("packet members missing, unexpected or repeated")
        if any(info.file_size > LIMIT for info in archive.infolist()):
            raise DataError("packet member exceeds 16 MiB")
        saved = {name: archive.read(name) for name in MEMBERS}
    expected = package(saved["course.csv"], saved["cards.csv"])
    for name in MEMBERS:
        if expected[name] != saved[name]:
            raise DataError(f"packet failed recomputation: {name}")
    return saved


def publish(path, write):
    """No-clobber publication on the same filesystem, including concurrent invocations."""
    with tempfile.NamedTemporaryFile(dir=path.parent) as temp:
        write(temp)
        temp.flush()
        os.fsync(temp.fileno())
        try:
            os.link(temp.name, path)
        except FileExistsError:
            raise DataError(f"{path}: already exists; choose a new output name") from None


def write_packet(stream, files):
    with ZipFile(stream, "w") as archive:
        for name, data in files.items():
            archive.writestr(ZipInfo(name), data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    build = sub.add_parser("build", help="import CSVs and write one review packet")
    build.add_argument("course", type=Path)
    build.add_argument("cards", type=Path)
    build.add_argument("output", type=Path)
    show = sub.add_parser("show", help="recompute the packet and inspect a table")
    show.add_argument("packet", type=Path)
    show.add_argument("--table", choices=["holes", "summary", "issues"], default="summary")
    show.add_argument("--player", help="exact player ID")
    export = sub.add_parser("export", help="verify and copy one packet member")
    export.add_argument("packet", type=Path)
    export.add_argument("member", choices=MEMBERS)
    export.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.action == "build":
        files = package(read_input(args.course), read_input(args.cards))
        publish(args.output, lambda stream: write_packet(stream, files))
        print(f"Saved {args.output}")
    else:
        files = reopen(args.packet)
        if args.action == "export":
            publish(args.output, lambda stream: stream.write(files[args.member]))
            print(f"Exported {args.member} to {args.output}")
        else:
            if args.player and args.player not in {r["player"] for r in csv.DictReader(
                    io.StringIO(files["summary.csv"].decode()))}:
                raise DataError(f"unknown player: {args.player}")
            reader = csv.DictReader(io.StringIO(files[args.table+".csv"].decode()))
            writer = csv.DictWriter(sys.stdout, fieldnames=reader.fieldnames, lineterminator="\n")
            writer.writeheader()
            writer.writerows(r for r in reader if not args.player or args.player == r["player"])


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, csv.Error, BadZipFile, RuntimeError, NotImplementedError) as exc:
        sys.exit(f"Error: {exc}")
