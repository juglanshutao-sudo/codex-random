#!/usr/bin/env python3
"""Compile signed Artin generators to printable, reversible workshop sheets."""
import argparse
import csv
from dataclasses import dataclass
import json
import math
from pathlib import Path
import re
import tempfile
import unicodedata

from sheets import render_sheet

MAX_CROSSINGS = 20_000
PAGE_ROWS = 14


def check(condition, message):
    if not condition:
        raise ValueError(message)


def fields(obj, required, optional, where):
    check(isinstance(obj, dict), f"{where} must be an object")
    missing = required.difference(obj)
    extra = obj.keys() - required - optional
    check(not missing, f"{where} is missing {', '.join(sorted(missing))}")
    check(not extra, f"{where} has unfamiliar field(s) {', '.join(sorted(extra))}")


def display_name(value, limit, where):
    check(isinstance(value, str) and value.strip() == value and bool(value)
          and all(c.isprintable() for c in value),
          f"{where} must be nonempty printable text without edge spaces")
    units = sum(2 if unicodedata.east_asian_width(c) in ("F", "W") else 1 for c in value)
    check(units <= limit, f"{where} exceeds {limit} display cells")


def permutation(value, ids, where):
    check(isinstance(value, list) and all(isinstance(i, str) for i in value)
          and sorted(value) == sorted(ids), f"{where} must list each thread ID once")


def validate(score):
    fields(score, {"title", "threads", "sections"}, {"start", "expect_end"}, "score")
    display_name(score["title"], 42, "title")
    threads = score["threads"]
    check(isinstance(threads, list) and 2 <= len(threads) <= 12, "use 2 to 12 threads")
    ids = []
    for i, thread in enumerate(threads, 1):
        where = f"threads[{i}]"
        fields(thread, {"id", "name", "ink"}, set(), where)
        code = thread["id"]
        check(isinstance(code, str) and re.fullmatch("[A-Z]", code) and code not in ids,
              f"{where}.id must be a unique uppercase letter A–Z")
        ids.append(code)
        display_name(thread["name"], 14, f"{where}.name")
        check(isinstance(thread["ink"], str) and re.fullmatch("#[a-fA-F0-9]{6}", thread["ink"]),
              f"{where}.ink must be a six-digit #RRGGBB color")
    start = score.get("start", ids)
    permutation(start, ids, "start")
    if "expect_end" in score:
        permutation(score["expect_end"], ids, "expect_end")
    sections = score["sections"]
    check(isinstance(sections, list) and len(sections) <= 2000, "use at most 2000 sections")
    count = 0
    for i, section in enumerate(sections, 1):
        where = f"sections[{i}]"
        fields(section, {"name", "word"}, {"repeat"}, where)
        display_name(section["name"], 22, f"{where}.name")
        repeat = section.get("repeat", 1)
        check(type(repeat) is int and 1 <= repeat <= MAX_CROSSINGS,
              f"{where}.repeat must be 1–{MAX_CROSSINGS} for at most {MAX_CROSSINGS} crossings")
        word = section["word"]
        check(isinstance(word, list), f"{where}.word must be a list of signed integers")
        count += len(word) * repeat
        check(count <= MAX_CROSSINGS, f"expanded score exceeds {MAX_CROSSINGS} crossings")
        for j, symbol in enumerate(word, 1):
            check(type(symbol) is int and 1 <= abs(symbol) < len(ids),
                  f"{where}.word[{j}] must be a signed lane index from 1 to {len(ids)-1}")
    return tuple(start)


@dataclass(frozen=True, slots=True)
class Crossing:
    number: int
    section: str
    repeat: int
    generator: int
    over: str
    under: str
    after: tuple
    entering: bool


def trace(sections, start):
    lanes = list(start)
    result = []
    for section in sections:
        if not section["word"]:
            continue
        for repetition in range(1, section.get("repeat", 1) + 1):
            for j, g in enumerate(section["word"]):
                pos = abs(g) - 1
                left, right = lanes[pos:pos+2]
                over, under = (left, right) if g > 0 else (right, left)
                lanes[pos:pos+2] = right, left
                result.append(Crossing(len(result) + 1, section["name"], repetition,
                                       g, over, under, tuple(lanes), j == 0))
    return result, tuple(lanes)


def no_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        check(key not in result, f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def load_score(source):
    with source.open("rb") as stream:
        raw = stream.read(2 * 1024 * 1024 + 1)
    check(len(raw) <= 2 * 1024 * 1024, "score exceeds the 2 MiB input limit")
    try:
        return json.loads(raw.decode("utf-8"), object_pairs_hook=no_duplicate_keys)
    except RecursionError as e:
        raise ValueError("JSON input is nested too deeply") from e


def dump(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_pass(directory, score, events, start, direction, origins=None):
    directory.mkdir()
    with (directory / "ledger.tsv").open("w", encoding="utf-8", newline="") as ledger, \
            (directory / "threads.tsv").open("w", encoding="utf-8", newline="") as thread_log:
        rows, tracks = (csv.writer(file, delimiter="\t", lineterminator="\n")
                        for file in (ledger, thread_log))
        rows.writerow(("step", "section", "repeat", "generator", "over", "under", "order"))
        tracks.writerow(("thread", "step", "from", "to", "role", "partner"))
        per_cord = {t["id"]: [] for t in score["threads"]}
        for e in events:
            i = abs(e.generator)
            p, q = (i, i + 1) if e.generator > 0 else (i + 1, i)
            rows.writerow((e.number, e.section, e.repeat, e.generator,
                           e.over, e.under, " ".join(e.after)))
            per_cord[e.over].append((e.over, e.number, p, q, "over", e.under))
            per_cord[e.under].append((e.under, e.number, q, p, "under", e.over))
        for track in per_cord.values():
            tracks.writerows(track)

    if origins is not None:
        with (directory / "crosswalk.tsv").open("w", encoding="utf-8", newline="") as stream:
            lookup = csv.writer(stream, delimiter="\t", lineterminator="\n")
            lookup.writerow(("unmake_step", "unmake_sheet", "unmake_pass", "make_step",
                             "make_sheet", "section", "make_pass"))
            for undo, source in zip(events, origins):
                lookup.writerow((undo.number, (undo.number-1)//PAGE_ROWS+1, undo.repeat,
                                 source.number, (source.number-1)//PAGE_ROWS+1,
                                 source.section, source.repeat))

    page_count = max(1, math.ceil(len(events) / PAGE_ROWS))
    for i in range(page_count):
        offset = PAGE_ROWS * i
        incoming = events[offset - 1].after if offset else start
        group = events[offset:offset + PAGE_ROWS]
        page_origins = origins[offset:offset + PAGE_ROWS] if origins is not None else []
        page = render_sheet(score, group, incoming, i + 1, page_count,
                            direction, len(events), page_origins)
        (directory / f"sheet-{i + 1:04}.svg").write_text(page, encoding="utf-8")
    return page_count


def build(source, destination):
    score = load_score(source)
    start = validate(score)
    forward, finish = trace(score["sections"], start)
    if "expect_end" in score:
        expected = tuple(score["expect_end"])
        check(expected == finish, f"expected {' '.join(expected)}, calculated {' '.join(finish)}")
    check(not destination.exists() and not destination.is_symlink(),
          f"output already exists: {destination}; choose a new folder")
    check(destination.parent.is_dir(), f"parent directory does not exist: {destination.parent}")
    inverse_sections = [
        {**s, "word": [-g for g in reversed(s["word"])]} for s in reversed(score["sections"])
    ]
    inverse = {**score, "start": list(finish), "sections": inverse_sections,
               "expect_end": list(start)}
    backward, restored = trace(inverse_sections, finish)
    if restored != start:
        raise RuntimeError("inverse trace failed to restore setup")
    with tempfile.TemporaryDirectory(prefix=".knotfolio-", dir=destination.parent) as temp:
        staging = Path(temp) / "folio"
        staging.mkdir()
        pages = write_pass(staging / "make", score, forward, start, "make")
        write_pass(staging / "unmake", score, backward, finish, "unmake", forward[::-1])
        dump(staging / "inverse.json", inverse)
        dump(staging / "manifest.json", dict(title=score["title"], crossings=len(forward),
             pages_per_direction=pages, start=start, finish=finish, restored=restored,
             rows_per_sheet=PAGE_ROWS, scheme="knotfolio/1"))
        staging.rename(destination)
    print(f"{score['title']} · {len(forward)} crossings · {pages} sheet(s) per direction")
    print("Finish  " + " ".join(finish))
    print("Return  " + " ".join(restored))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("score", type=Path, help="UTF-8 JSON score")
    parser.add_argument("output", type=Path, help="new output directory")
    args = parser.parse_args()
    try:
        build(args.score, args.output)
    except (OSError, ValueError) as e:
        parser.exit(2, f"knotfolio: {e}\n")


if __name__ == "__main__":
    main()
