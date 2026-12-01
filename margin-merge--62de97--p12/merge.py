#!/usr/bin/env python3
"""Merge two revisions of a common UTF-8 document."""
import argparse
from dataclasses import dataclass
from difflib import SequenceMatcher
import hashlib
import json
from pathlib import Path
import sys


def lines(text):
    """Split at LF only, preserving CRLF and unterminated last lines."""
    pieces = text.split("\n")
    return [piece + "\n" for piece in pieces[:-1]] + ([pieces[-1]] if pieces[-1] else [])


@dataclass(frozen=True)
class Edit:
    start: int
    stop: int
    side: str
    put: list


def edits(base, variant, side):
    matcher = SequenceMatcher(None, base, variant, autojunk=False)
    return [Edit(i, j, side, variant[k:l]) for op, i, j, k, l in matcher.get_opcodes()
            if op != "equal"]


def groups(changes):
    """Cluster overlapping intervals, keeping insertions on either boundary independent."""
    current = []
    start = stop = None
    for e in sorted(changes, key=lambda e: (e.start, e.stop)):
        same_insertion = e.start == e.stop == start == stop
        if current and not (e.start < stop or same_insertion):
            yield start, stop, current
            current = []
        if not current:
            start, stop = e.start, e.stop
        current.append(e)
        stop = max(e.stop, stop)
    if current:
        yield start, stop, current


def apply_region(base, start, stop, changes, side):
    out, pos = [], start
    for e in changes:
        if e.side == side:
            out.extend(base[pos:e.start])
            out.extend(e.put)
            pos = e.stop
    return out + base[pos:stop]


def segments(base, left, right):
    pos = 0
    for i, j, group in groups(edits(base, left, "left") + edits(base, right, "right")):
        if pos < i:
            yield "unchanged", [base[pos:i]] * 3
        a = base[i:j]
        l = apply_region(base, i, j, group, "left")
        r = apply_region(base, i, j, group, "right")
        if l == r:
            kind = "both"
        elif a == l:
            kind = "right"
        elif a == r:
            kind = "left"
        else:
            kind = "conflict"
        yield kind, [a, l, r]
        pos = j
    if pos < len(base):
        yield "unchanged", [base[pos:]] * 3


NAMES = ("base", "left", "right")


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def merge(texts):
    inputs = [lines(text) for text in texts]
    cursor = [0, 0, 0]
    blocks = []
    conflicts = 0
    for kind, versions in segments(*inputs):
        block = {"kind": kind}
        for k, name in enumerate(NAMES):
            end = cursor[k] + len(versions[k])
            block[name] = {"lines": [cursor[k], end], "text": "".join(versions[k])}
            cursor[k] = end
        if kind == "conflict":
            conflicts += 1
            block["id"] = f"C{conflicts}"
        blocks.append(block)
    return {"format": "margin-merge/1", "inputs": dict(zip(NAMES, map(digest, texts))),
            "conflicts": conflicts, "blocks": blocks}


def marker_width(report):
    width = 7
    for block in report["blocks"]:
        for name in NAMES:
            for line in lines(block[name]["text"]):
                if line and line[0] in "<|=>":
                    width = max(width, len(line) - len(line.lstrip(line[0])) + 1)
    return width


def render(report, choices):
    parts = []
    width = marker_width(report)
    pending = 0
    for block in report["blocks"]:
        if block["kind"] != "conflict":
            name = "right" if block["kind"] == "right" else "left"
            parts.append(block[name]["text"])
        elif block["id"] in choices:
            parts.append(block[choices[block["id"]]]["text"])
        else:
            pending += 1
            # A marker always begins a fresh line. Exact input bytes remain in the report.
            if parts and parts[-1] and not parts[-1].endswith("\n"):
                parts.append("\n")
            for char, name in [("<", "left"), ("|", "base"), ("=", "right")]:
                parts.append(char * width + " " + name.upper() + " " + block["id"] + "\n")
                text = block[name]["text"]
                parts.append(text)
                if text and not text.endswith("\n"):
                    parts.append("\n")
            parts.append(">" * width + " END " + block["id"] + "\n")
    return "".join(parts), pending


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    for name in NAMES:
        p.add_argument(name, type=Path)
    p.add_argument("--json", action="store_true", help="write a lossless, line-addressed merge report")
    p.add_argument("--choose", action="append", default=[], metavar="ID=SIDE",
                   help="resolve one conflict with base, left or right; may be repeated")
    args = p.parse_args(argv)
    try:
        texts = [getattr(args, name).read_bytes().decode("utf-8") for name in NAMES]
        if any("\0" in t for t in texts):
            raise ValueError("NUL bytes are outside the supported text format")
        report = merge(texts)
        ids = {b["id"] for b in report["blocks"] if "id" in b}
        choices = {}
        for token in args.choose:
            key, sep, side = token.partition("=")
            if not sep or side not in NAMES or key not in ids or key in choices:
                raise ValueError("invalid or repeated resolution: " + token)
            choices[key] = side
        out, pending = render(report, choices)
        if args.json:
            report["choices"] = choices
            report["unresolved"] = pending
            out = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
        sys.stdout.buffer.write(out.encode())
        return 1 if pending else 0
    except (OSError, ValueError) as exc:
        print(f"margin-merge: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
