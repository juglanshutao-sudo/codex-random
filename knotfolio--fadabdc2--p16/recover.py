#!/usr/bin/env python3
"""Find a pause in a Knotfolio make book, save it, or reopen its A6 bench card."""
import argparse
import csv
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import tempfile
import xml.etree.ElementTree as ET

from knotfolio import PAGE_ROWS, check, fields, load_score, trace, validate
from sheets import DARK, MONO, PAPER, QUIET, RUST, SERIF, add, fit, line, tag, text


@dataclass
class Folio:
    title: str
    start: tuple
    events: list
    signature: str

    def order(self, done):
        return self.events[done-1].after if done else self.start


def read_folio(directory):
    manifest = load_score(directory / "manifest.json")
    check(isinstance(manifest, dict) and manifest.get("scheme") == "knotfolio/1"
          and manifest.get("rows_per_sheet") == PAGE_ROWS, "expected a knotfolio/1 folio")
    inverse = load_score(directory / "inverse.json")
    end = validate(inverse)
    start = inverse.get("expect_end")
    check(start is not None and manifest.get("start") == start
          and manifest.get("finish") == list(end)
          and manifest.get("title") == inverse["title"], "folio metadata disagree")
    sections = [{**s, "word": [-g for g in reversed(s["word"])]}
                for s in reversed(inverse["sections"])]
    events, finish = trace(sections, start)
    check(end == finish and len(events) == manifest.get("crossings"), "folio endpoints disagree")
    with (directory / "make/ledger.tsv").open(encoding="utf-8", newline="") as stream:
        rows = csv.reader(stream, delimiter="\t")
        check(next(rows, None) == ["step", "section", "repeat", "generator", "over", "under", "order"],
              "unexpected make ledger header")
        for event in events:
            expected = [str(event.number), event.section, str(event.repeat), str(event.generator),
                        event.over, event.under, " ".join(event.after)]
            check(next(rows, None) == expected, f"make ledger disagrees at row {event.number}")
        check(next(rows, None) is None, "make ledger contains extra rows")
    canonical = json.dumps(inverse, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    signature = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return Folio(inverse["title"], tuple(start), events, signature)


def where(direction, row):
    return f"{direction} sheet {(row-1)//PAGE_ROWS+1:02}, row {row}"


def coords(folio, done):
    events = folio.events
    last = events[done-1] if done else None
    following = events[done] if done < len(events) else None
    location = f"{last.section} · pass {last.repeat}" if last else "starting order"
    last_move = f"{last.over} over {last.under}" if last else "no crossing yet"
    resume = (where("make", done+1) + f" · {following.over} over {following.under}"
              if following else "finished")
    undo = (where("unmake", len(events)-done+1) + f" · {last_move}"
            if last else "setup · nothing to undo")
    return location, last_move, resume, undo


def show(folio, done):
    location, last, resume, undo = coords(folio, done)
    print(f"After make row {done} · {location} · {last}")
    print(f"  Continue   {resume}")
    print(f"  Roll back  {undo}")


def observe(folio, order, between, last):
    ids = folio.start
    check(sorted(order) == sorted(ids), "order must contain the folio's thread IDs once each")
    low, high = between if between is not None else (0, len(folio.events))
    check(0 <= low <= high <= len(folio.events), f"range must be within 0–{len(folio.events)}")
    if last is not None:
        check(len(last) == 2 and all(code in ids for code in last) and last[0] != last[1],
              "last movement requires two distinct thread IDs, over then under")
    matches = []
    for done in range(low, high+1):
        if tuple(order) != folio.order(done):
            continue
        if last is not None and (done == 0 or
                (folio.events[done-1].over, folio.events[done-1].under) != tuple(last)):
            continue
        matches.append(done)
    return matches


def write_new(path, contents):
    check(not path.exists() and not path.is_symlink(), f"output already exists: {path}")
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent) as stream:
        stream.write(contents)
        stream.flush()
        os.link(stream.name, path)


def card_svg(folio, done):
    order = folio.order(done)
    location, last, resume, undo = coords(folio, done)
    root = ET.Element("svg", {"xmlns": "http://www.w3.org/2000/svg", "width": "148mm",
                              "height": "105mm", "viewBox": "0 0 560 397", "role": "img"})
    add(root, "title").text = f"{folio.title}, bookmark after make row {done}"
    add(root, "rect", width=560, height=397, fill=PAPER)
    tag(root, 25, 34, "KNOTFOLIO  /  WORKING BOOKMARK")
    text(root, 535, 34, "A6", 13, QUIET, MONO, text_anchor="end")
    line(root, 25, 47, 535, 47, DARK)
    text(root, 24, 91, folio.title, fit(folio.title, 44, 510, 1), family=SERIF)
    note = f"After make row {done}   /   {location}"
    text(root, 25, 120, note, fit(note, 16, 510, .66), RUST, MONO)
    tag(root, 25, 151, "CORD ORDER  /  LEFT TO RIGHT")
    for i, code in enumerate(order):
        x = 38 + i * min(40, 474 / max(1, len(order)-1))
        add(root, "circle", cx=x, cy=177, r=12, fill=PAPER, stroke=DARK, stroke_width=1.3)
        text(root, x, 182, code, 15, family=MONO, font_weight="bold", text_anchor="middle")
    line(root, 25, 201, 535, 201)
    for y, label, data in [(230, "LAST MOVE", last), (266, "CONTINUE", resume),
                           (302, "ROLL BACK", undo)]:
        tag(root, 25, y, label)
        text(root, 134, y, data, 16)
    line(root, 25, 323, 535, 323, DARK)
    text(root, 25, 349, "Match the last visible crossing before continuing.", 15)
    text(root, 25, 372, "Different braids can have the same end order.", 13, QUIET)
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode") + "\n"


def reopen(folio, path):
    note = load_score(path)
    fields(note, {"schema", "folio_sha256", "done", "order"}, set(), "bookmark")
    check(note["schema"] == "knotfolio-bookmark/1", "unknown bookmark schema")
    check(note["folio_sha256"] == folio.signature, "bookmark belongs to a different folio")
    done = note["done"]
    check(type(done) is int and 0 <= done <= len(folio.events), "invalid bookmark row")
    check(note["order"] == list(folio.order(done)), "bookmark order disagrees with score")
    return done


def run(args):
    folio = read_folio(args.folio)
    print(folio.title)
    if args.action == "open":
        done = reopen(folio, args.bookmark)
        if args.card:
            write_new(args.card, card_svg(folio, done))
        print("Selected order  " + " ".join(folio.order(done)))
        show(folio, done)
        return 0
    order = tuple("".join(args.order.split()))
    matches = observe(folio, order, args.between, args.last)
    if args.action == "mark":
        check(args.done in matches, "chosen row does not match the observations")
        note = dict(schema="knotfolio-bookmark/1", folio_sha256=folio.signature,
                    done=args.done, order=list(order))
        write_new(args.bookmark, json.dumps(note, indent=2) + "\n")
        show(folio, args.done)
        return 0
    print("Observed order  " + " ".join(order))
    if not matches:
        print("no matching checkpoint")
        return 1
    print(f"{len(matches)} candidate checkpoint{'s' if len(matches)!=1 else ''}. "
          "Different braids can have the same end order.")
    for done in matches:
        show(folio, done)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for verb, help_text in [("find", "list all matching completed make rows"),
                            ("mark", "save one explicitly selected matching row")]:
        command = commands.add_parser(verb, help=help_text)
        command.add_argument("folio", type=Path)
        command.add_argument("order", help="cord IDs left to right, e.g. EDCBA")
        command.add_argument("--last", nargs=2, metavar=("OVER", "UNDER"),
                             help="visible last move in make direction")
        command.add_argument("--between", nargs=2, type=int, metavar=("MIN", "MAX"),
                             help="completed make-row interval, inclusive")
        if verb == "mark":
            command.add_argument("done", type=int, help="chosen completed make row")
            command.add_argument("bookmark", type=Path, help="new JSON bookmark file")
    command = commands.add_parser("open", help="reopen a bookmark and optionally print a card")
    command.add_argument("folio", type=Path)
    command.add_argument("bookmark", type=Path)
    command.add_argument("--card", type=Path, help="new A6 landscape SVG")
    args = parser.parse_args()
    try:
        return run(args)
    except (OSError, ValueError, csv.Error) as e:
        parser.exit(2, f"knotfolio recovery: {e}\n")


if __name__ == "__main__":
    raise SystemExit(main())
