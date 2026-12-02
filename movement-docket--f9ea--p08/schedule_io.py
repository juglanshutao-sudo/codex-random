"""Read the director's declared inventory, exceptions and movement assignments."""
import csv
from dataclasses import dataclass
import json
from pathlib import Path
import re


class InputError(ValueError):
    pass


def require(condition, detail):
    if not condition:
        raise InputError(detail)


def keys(obj, required, optional=()):
    require(isinstance(obj, dict), "expected an object")
    for name in required:
        require(name in obj, f"missing field {name!r}")
    for name in obj:
        require(name in (*required, *optional), f"unknown field {name!r}")


def label(value, field):
    require(isinstance(value, str) and value and value.strip() == value and value.isprintable(),
            f"{field} must be a nonempty printable string without edge spaces")
    return value


def labels(value, field, allowed=None):
    require(isinstance(value, list) and value, f"{field} needs a nonempty list")
    for entry in value:
        label(entry, field)
        require(allowed is None or entry in allowed, f"unknown {field} {entry!r}")
    require(len(set(value)) == len(value), f"duplicate member in {field}")
    return tuple(value)


def board_list(value, inventory=None):
    require(isinstance(value, str), "boards must be a string such as 1-3,7")
    result = set()
    for part in value.split(","):
        match = re.fullmatch(r"([1-9][0-9]{0,3})(?:-([1-9][0-9]{0,3}))?", part.strip())
        require(match, f"invalid board number or range {part!r} (1..9999)")
        start = int(match[1])
        end = int(match[2] or start)
        require(end >= start, f"descending board range {part}")
        group = set(range(start, end + 1))
        require(not result & group, f"repeated board in range {part}")
        result.update(group)
    require(inventory is None or result <= inventory, f"boards {value!r} outside inventory")
    return frozenset(result)


def compact(boards):
    groups = []
    for n in sorted(boards):
        if groups and n == groups[-1][1] + 1:
            groups[-1][1] = n
        else:
            groups.append([n, n])
    return ",".join(str(a) if a == b else f"{a}-{b}" for a, b in groups)


def unique_keys(items):
    obj = {}
    for key, value in items:
        require(key not in obj, f"duplicate JSON key {key!r}")
        obj[key] = value
    return obj


@dataclass(frozen=True)
class Rules:
    name: str
    rounds: int
    pairs: tuple
    tables: tuple
    boards: frozenset
    copies: dict | None
    targets: dict
    sitouts: set
    relays: dict
    rematches: dict


def plan(path):
    with Path(path).open(encoding="utf-8-sig") as source:
        obj = json.load(source, object_pairs_hook=unique_keys)
    keys(obj, ["name", "rounds", "pairs", "tables", "boards"], ["targets", "sitouts", "relays", "rematches", "copies"])
    name = label(obj["name"], "name")
    rounds = obj["rounds"]
    require(type(rounds) is int and 1 <= rounds <= 999, "rounds must be an integer in 1..999")
    pairs = labels(obj["pairs"], "pair")
    tables = labels(obj["tables"], "table")
    boards = board_list(obj["boards"])

    copies = None
    if "copies" in obj:
        require(isinstance(obj["copies"], dict) and obj["copies"], "copies needs a nonempty board inventory")
        copies = {label(copy, "copy"): board_list(group, boards) for copy, group in obj["copies"].items()}

    def valid_round(n):
        require(type(n) is int and 1 <= n <= rounds, f"round {n!r} outside session")
        return n

    targets = dict.fromkeys(pairs, boards)
    exceptions = obj.get("targets", {})
    require(isinstance(exceptions, dict), "targets must be a pair-to-board-set object")
    for pair, target in exceptions.items():
        require(pair in pairs, f"unknown target pair {pair!r}")
        targets[pair] = board_list(target, boards)
    sitouts = set()
    by_round = obj.get("sitouts", {})
    require(isinstance(by_round, dict), "sitouts must be a round-to-pairs object")
    for rnd, lineup in by_round.items():
        require(re.fullmatch(r"[1-9][0-9]{0,2}", rnd), f"invalid sitout round {rnd!r}")
        for pair in labels(lineup, "sitout pair", pairs):
            sitouts.add((valid_round(int(rnd)), pair))

    relays = {}
    for field in ["relays", "rematches"]:
        require(isinstance(obj.get(field, []), list), f"{field} must be a list")
    for relay in obj.get("relays", []):
        keys(relay, ["round", "tables", "boards", "copy"])
        n = valid_round(relay["round"])
        allowed = frozenset(labels(relay["tables"], "relay table", tables))
        require(len(allowed) >= 2, "a relay needs at least two tables")
        copy = label(relay["copy"], "copy")
        relay_boards = board_list(relay["boards"], boards)
        check_copy(copy, relay_boards, copies, "relay")
        for b in relay_boards:
            key = n, copy, b
            require(key not in relays, f"overlapping relay for round {n}, copy {copy}, board {b}")
            relays[key] = allowed
    rematches = {}
    for rematch in obj.get("rematches", []):
        keys(rematch, ["pairs", "rounds"])
        opponents = tuple(sorted(labels(rematch["pairs"], "rematch pair", pairs)))
        require(len(opponents) == 2, "rematch needs exactly two pairs")
        values = rematch["rounds"]
        require(isinstance(values, list) and len(values) >= 2, "rematch needs two or more rounds")
        permitted = {valid_round(n) for n in values}
        require(len(permitted) == len(values), "round repeated in rematch declaration")
        require(opponents not in rematches, f"duplicate rematch declaration {opponents}")
        rematches[opponents] = permitted
    return Rules(name, rounds, pairs, tables, boards, copies, targets, sitouts, relays, rematches)


@dataclass(frozen=True)
class Row:
    round: int
    table: str
    ns: str
    ew: str
    boards: frozenset
    copy: str
    line: int

    def site(self):
        return dict(round=self.round, table=self.table, line=self.line)

    @property
    def playing(self):
        return bool(self.ns and self.ew)


def check_copy(copy, boards, inventory, context):
    if inventory is None:
        return
    require(copy in inventory, f"{context}: unknown physical copy {copy!r}")
    missing = boards - inventory[copy]
    require(not missing, f"{context}: copy {copy!r} lacks boards {compact(missing)}")


def schedule(path, rules):
    headers = ["round", "table", "ns", "ew", "boards", "copy"]
    with Path(path).open(newline="", encoding="utf-8-sig") as source:
        reader = csv.DictReader(source, strict=True)
        require(reader.fieldnames and sorted(reader.fieldnames) == sorted(headers),
                f"expected CSV columns {','.join(headers)}")
        rows = []
        for raw in reader:
            try:
                require(None not in raw and None not in raw.values(), "wrong column count")
                row = {key: value.strip() for key, value in raw.items()}
                rnd = row["round"]
                require(re.fullmatch(r"[1-9][0-9]{0,2}", rnd) and int(rnd) <= rules.rounds, "unknown round")
                require(row["table"] in rules.tables, f"unknown table {row['table']!r}")
                require(row["ns"] or row["ew"], "both seats are empty")
                for seat in ("ns", "ew"):
                    require(not row[seat] or row[seat] in rules.pairs, f"unknown {seat} pair {row[seat]!r}")
                boards = board_list(row["boards"], rules.boards)
                copy = label(row["copy"], "copy")
                check_copy(copy, boards, rules.copies, "assignment")
                rows.append(Row(int(rnd), row["table"], row["ns"], row["ew"], boards, copy, reader.line_num))
            except InputError as exc:
                raise InputError(f"CSV line {reader.line_num}: {exc}") from exc
        return sorted(rows, key=lambda row: (row.round, row.table, row.line))
