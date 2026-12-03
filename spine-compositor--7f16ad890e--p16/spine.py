#!/usr/bin/env python3
"""藏脊诗排字台 · create, reopen and typeset an ordered mesostic."""
import argparse
import bisect
import hashlib
import json
import os
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

from engine import Score, clean_spine, clear, forbidden, tokenize

FORMAT = "ordered-mesostic/1"
WING_FORMAT = "ordered-mesostic/2"


def fingerprint(source):
    return hashlib.sha256(source.encode("utf-8")).hexdigest()


def single_line(value):
    return isinstance(value, str) and value.strip() and value.isprintable()


def write_new(path, text):
    # Link a finished sibling into place. A racing writer cannot be overwritten.
    with NamedTemporaryFile(dir=path.parent, delete=False) as output:
        temp = Path(output.name)
        try:
            output.write(text.encode("utf-8"))
            output.flush()
            os.fsync(output.fileno())
            os.link(temp, path)
        finally:
            temp.unlink(missing_ok=True)


def bounds(row):
    offsets = [row["start"], *row.get("wings", [])]
    return min(offsets), max(offsets)


def check(book):
    if not isinstance(book, dict) or book.get("format") not in (FORMAT, WING_FORMAT):
        raise ValueError("unknown score format")
    for key in ("title", "source_name", "spine"):
        if not single_line(book.get(key)):
            raise ValueError(f"invalid {key}")
    source = book.get("source")
    if not isinstance(source, str) or fingerprint(source) != book.get("sha256"):
        raise ValueError("source checksum mismatch")
    spine = clean_spine(book["spine"])
    rule = book.get("rule")
    if spine != book["spine"] or type(rule) is not int or rule not in (50, 100):
        raise ValueError("invalid spine or rule")
    rows = book.get("lines")
    if not isinstance(rows, list) or len(rows) != len(spine):
        raise ValueError("line count does not match spine")
    words = {w.start: w for w in tokenize(source)}
    pieces = []
    previous_end = 0
    for i, row in enumerate(rows):
        if not isinstance(row, dict) or any(type(row.get(k)) is not int
                                            for k in ("start", "anchor", "end")):
            raise ValueError(f"line {i+1}: invalid source offsets")
        lo, at, hi = (row[k] for k in ("start", "anchor", "end"))
        if lo not in words or hi != words[lo].end or not lo <= at < hi:
            raise ValueError(f"line {i+1}: word boundary, anchor or source order mismatch")
        if source[at].upper() != spine[i]:
            raise ValueError(f"line {i+1}: wrong spine letter at offset {at}")
        left, right = source[lo:at].lower(), source[at+1:hi].lower()
        offsets = row.get("wings", [])
        if ("wings" in row and book["format"] != WING_FORMAT or
                not isinstance(offsets, list) or
                any(type(k) is not int or k not in words for k in offsets) or
                offsets != sorted(set(offsets)) or lo in offsets):
            raise ValueError(f"line {i+1}: invalid wing word offsets")
        before = [words[k].text.lower() for k in offsets if k < lo]
        after = [words[k].text.lower() for k in offsets if k > lo]
        if before:
            left = " ".join(before + [left])
        if after:
            right = " ".join([right] + after)
        first, last = bounds(row)
        if first < previous_end:
            raise ValueError(f"line {i+1}: overlapping or out-of-order source words")
        if i and not clear(pieces[-1][2] + left, forbidden(spine[i-1], spine[i], rule)):
            raise ValueError(f"lines {i}–{i+1}: forbidden letter between anchors")
        pieces.append((left, spine[i], right))
        previous_end = words[last].end
    return pieces


def render(book):
    pieces = check(book)
    width = max(len(left) for left, _, _ in pieces)
    lines = [left.rjust(width) + mark + right for left, mark, right in pieces]
    return book["title"] + "\n\n" + "\n".join(lines) + "\n"


def audit(book):
    pieces = check(book)
    source = book["source"]
    line_starts = [0] + [i+1 for i, c in enumerate(source) if c == "\n"]
    report = [f"Verified {len(pieces)} lines · {book['rule']}% · {book['spine']}",
              f"Source {book['source_name']} · SHA-256 {book['sha256']}",
              "Offsets are zero-based Unicode code points; line and column are one-based."]
    words = {w.start: w for w in tokenize(source)}
    for i, (row, (left, mark, right)) in enumerate(zip(book["lines"], pieces)):
        at = row["anchor"]
        line = bisect.bisect_right(line_starts, at)
        report.append(f"{i+1:02}  {mark}  {source[row['start']:row['end']]}  "
                      f"[{row['start']},{row['end']})  @{at}  L{line} C{at-line_starts[line-1]+1}")
        for offset in row.get("wings", []):
            w = words[offset]
            wl = bisect.bisect_right(line_starts, offset)
            side = "left" if offset < row["start"] else "right"
            report.append(f"    {side} wing  {w.text}  [{offset},{w.end})  L{wl} C{offset-line_starts[wl-1]+1}")
        if i:
            previous = pieces[i-1]
            banned = "".join(sorted(forbidden(previous[1], mark, book["rule"])))
            report.append(f"    {previous[1]}→{mark}  {previous[2]!r} + {left!r}  excludes {banned}  OK")
    return "\n".join(report) + "\n"


def replacements(book, number):
    pieces = check(book)
    rows = book["lines"]
    if not 1 <= number <= len(rows):
        raise ValueError(f"line must be within 1..{len(rows)}")
    i = number - 1
    spine, rule = book["spine"], book["rule"]
    previous = rows[i-1] if i else None
    following = rows[i+1] if i+1 < len(rows) else None
    own = rows[i]
    lower, upper = editing_window(book, i)
    for k in own.get("wings", []):
        if k < own["start"]:
            lower = max(lower, k)
        else:
            upper = min(upper, k)
    for w in tokenize(book["source"]):
        if not lower < w.start < upper:
            continue
        for pos, char in enumerate(w.text.upper()):
            if char != spine[i]:
                continue
            if previous and not clear(pieces[i-1][2] + w.text[:pos], forbidden(spine[i-1], char, rule)):
                continue
            if following and not clear(w.text[pos+1:] + pieces[i+1][0], forbidden(char, spine[i+1], rule)):
                continue
            yield {**own, "start": w.start, "anchor": w.start+pos, "end": w.end}


def editing_window(book, i):
    rows = book["lines"]
    lower = bounds(rows[i-1])[1] if i else -1
    upper = bounds(rows[i+1])[0] if i+1 < len(rows) else len(book["source"])
    return lower, upper


def wing_candidates(book, number):
    check(book)
    rows = book["lines"]
    if not 1 <= number <= len(rows):
        raise ValueError(f"line must be within 1..{len(rows)}")
    i = number-1
    center = rows[i]["start"]
    lower, upper = editing_window(book, i)
    spine, rule = book["spine"], book["rule"]
    bans_left = forbidden(spine[i-1], spine[i], rule) if i else set()
    bans_right = forbidden(spine[i], spine[i+1], rule) if i+1 < len(rows) else set()
    for w in tokenize(book["source"]):
        if lower < w.start < upper and w.start != center:
            banned = bans_left if w.start < center else bans_right
            if clear(w.text, banned):
                yield w


def edit_wings(book, args):
    choices = wing_candidates(book, args.line)
    # Advance the generator before accessing the requested row: this validates the book and line.
    candidates = {w.start: w for w in choices}
    row = book["lines"][args.line-1]
    offsets = row.get("wings", [])
    if args.cmd == "wings":
        for k, w in candidates.items():
            mark = "*" if k in offsets else " "
            side = "left" if k < row["start"] else "right"
            print(f"{mark} {k:6}  {side:5} {w.text}")
        if not candidates:
            print("No eligible wing words within neighboring lines.")
        return
    if args.offset not in candidates:
        raise ValueError("wing must be an eligible whole word in source order; see wings")
    if args.remove:
        if args.offset not in offsets:
            raise ValueError("wing is not in this line")
        row["wings"] = [k for k in offsets if k != args.offset]
    else:
        if args.offset in offsets:
            raise ValueError("wing already present")
        row["wings"] = sorted([*offsets, args.offset])
    book["format"] = WING_FORMAT
    poem = render(book)
    save(args.output, book)
    print(poem, end="")


def save(path, book):
    write_new(path, json.dumps(book, ensure_ascii=False, indent=2) + "\n")


def load(path):
    return json.loads(path.read_bytes().decode("utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="cmd", required=True)
    compose = cmds.add_parser("compose", help="choose an edition and save a source-embedded score")
    compose.add_argument("source", type=Path)
    compose.add_argument("spine")
    compose.add_argument("score", type=Path)
    compose.add_argument("--rule", choices=(50, 100), type=int, default=100)
    compose.add_argument("--edition", type=int, default=1, help="one-based path rank")
    compose.add_argument("--title", default="Untitled")
    for name in ("read", "verify", "export", "choices", "revise", "wings", "wing"):
        sub = cmds.add_parser(name)
        sub.add_argument("score", type=Path)
        if name in ("choices", "revise", "wings", "wing"):
            sub.add_argument("line", type=int, help="one-based poem line")
        if name == "revise":
            sub.add_argument("anchor", type=int, help="source character offset from choices")
            sub.add_argument("output", type=Path)
        if name == "wing":
            sub.add_argument("offset", type=int, help="source word start from wings")
            sub.add_argument("output", type=Path)
            sub.add_argument("--remove", action="store_true")
        if name == "verify":
            sub.add_argument("--source", type=Path, help="compare the original UTF-8 file")
        if name == "export":
            sub.add_argument("output", type=Path)
            sub.add_argument("--notes", action="store_true", help="append source and interval audit")
    args = parser.parse_args()
    if args.cmd == "compose":
        source = args.source.read_bytes().decode("utf-8")
        score = Score(source, args.spine, args.rule)
        book = {"format": FORMAT, "title": args.title, "spine": score.spine, "rule": args.rule,
                "source_name": args.source.name, "source": source, "sha256": fingerprint(source),
                "lines": score.edition(args.edition)}
        poem = render(book)
        save(args.score, book)
        print(f"Saved edition {args.edition} of {score.count} · {args.score}", file=sys.stderr)
        print(poem, end="")
    else:
        book = load(args.score)
        if args.cmd == "verify":
            report = audit(book)
            if args.source and hashlib.sha256(args.source.read_bytes()).hexdigest() != book["sha256"]:
                raise ValueError("external source checksum mismatch")
            print(report, end="")
        elif args.cmd in ("wings", "wing"):
            edit_wings(book, args)
        elif args.cmd in ("choices", "revise"):
            choices = replacements(book, args.line)
            if args.cmd == "choices":
                for row in choices:
                    lo, at, hi = (row[k] for k in ("start", "anchor", "end"))
                    src = book["source"]
                    marker = "*" if row == book["lines"][args.line-1] else " "
                    print(f"{marker} {at:6}  {src[lo:at].lower()}{src[at].upper()}{src[at+1:hi].lower()}")
            else:
                row = next((r for r in choices if r["anchor"] == args.anchor), None)
                if row is None:
                    raise ValueError("illegal replacement; list valid source offsets with choices")
                book["lines"][args.line-1] = row
                poem = render(book)
                save(args.output, book)
                print(poem, end="")
        elif args.cmd == "read":
            print(render(book), end="")
        else:
            poem = render(book)
            if args.notes:
                poem += "\n" + audit(book)
            write_new(args.output, poem)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RecursionError) as error:
        sys.exit(f"spine: {error}")
