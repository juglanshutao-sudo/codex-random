#!/usr/bin/env python3
"""Scan, review and split GPX 1.1 track segments."""
import argparse
import json
import os
import re
from pathlib import Path
import sys
import tempfile
from xml.parsers import expat
from xml.sax.saxutils import escape

from lxml import etree
from core import FORMAT, LEGACY_FORMAT, NS, analyze, parse, seconds_limit


def new_file(path, data):
    """Publish all bytes together and refuse to replace any existing entry."""
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".trace-breaks-", delete=False) as f:
            temp = Path(f.name)
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        try:
            os.link(temp, path)
        except FileExistsError:
            raise ValueError(f"destination already exists: {path}. Choose a new path.") from None
    finally:
        if temp:
            temp.unlink(missing_ok=True)


def save_json(path, value):
    new_file(path, (json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode())


def read_review(path):
    plan = json.loads(path.read_bytes())
    if not isinstance(plan, dict) or plan.get("format") not in (FORMAT, LEGACY_FORMAT):
        raise ValueError("unrecognized review file; run scan first")
    if not isinstance(plan.get("candidates"), list) or not isinstance(plan.get("policy"), dict):
        raise ValueError("incomplete review file")
    seconds = plan["policy"].get("seconds")
    if plan["format"] == FORMAT and not isinstance(seconds, str):
        raise ValueError("review policy must store decimal seconds as a string")
    if plan["format"] == LEGACY_FORMAT and type(seconds) not in (float, int):
        raise ValueError("legacy review policy must store numeric seconds")
    seconds_limit(seconds)
    return plan


def summary(plan):
    segs = [s for t in plan["tracks"] for s in t["segments"]]
    print(f"{len(plan['tracks'])} tracks / {len(segs)} segments / {sum(s['points'] for s in segs)} points")
    print(f"{len(plan['candidates'])} candidate edges / {len(plan['warnings'])} timestamp warnings")


def display(event):
    elapsed = "unavailable" if event["elapsed_s"] is None else event["elapsed_s"] + " s"
    state = ("KEEP · segment metadata" if event["retain_segment"] else event["decision"] or "undecided")
    print(f"{event['id']}  {event['distance_m']:.2f} m  {elapsed}  {', '.join(event['reasons'])}  [{state}]")
    for label in ("before", "after"):
        point = event[label]
        print(f"  {label:6} {point['lat']}, {point['lon']}  {point['time'] or 'time unavailable'}")


def scan(args):
    data = args.source.read_bytes()
    plan = analyze(parse(data), data, args.seconds, args.meters, args.match)
    save_json(args.out, plan)
    summary(plan)
    for event in plan["candidates"][:12]:
        display(event)
    if len(plan["candidates"]) > 12:
        print(f"Showing first 12. All {len(plan['candidates'])} edges are in {args.out}.")
    print(f"Review saved to {args.out}")


def review(args):
    plan = read_review(args.plan)
    candidates = {c["id"]: c for c in plan["candidates"]}
    cut = {key for group in args.cut for key in group}
    keep = {key for group in args.keep for key in group}
    if cut & keep:
        raise ValueError(f"conflicting decisions: {', '.join(sorted(cut & keep))}")
    unknown = (cut | keep) - candidates.keys()
    if unknown:
        raise ValueError(f"unknown edge: {', '.join(sorted(unknown))}")
    scripted = bool(cut or keep or args.keep_rest)
    if not scripted and not sys.stdin.isatty() and any(e["decision"] is None for e in candidates.values()):
        raise ValueError("interactive review requires a terminal; use --cut, --keep or --keep-rest")
    for key, event in candidates.items():
        if key in cut:
            if event["retain_segment"]:
                raise ValueError(f"{key}: segment-level metadata requires keeping this segment intact")
            event["decision"] = "cut"
        elif key in keep or (args.keep_rest and event["decision"] is None):
            event["decision"] = "keep"
        elif not scripted and event["decision"] is None:
            display(event)
            while True:
                choice = input("Cut before the second point [c], keep [k], save and stop [s]? ").strip().lower()
                if choice in ("c", "k", "s"):
                    break
            if choice == "s":
                break
            event["decision"] = "cut" if choice == "c" else "keep"
    save_json(args.out, plan)
    print(f"Saved {args.out} · " + " / ".join(
        f"{sum(e['decision'] == d for e in candidates.values())} {name}"
        for d, name in (("cut", "cut"), ("keep", "keep"), (None, "undecided"))))


def verify_review(plan, measured):
    if plan.get("source_sha256") != measured["source_sha256"]:
        raise ValueError("source bytes no longer match review SHA-256; scan this version first")
    if len(plan["candidates"]) != len(measured["candidates"]):
        raise ValueError("candidate list differs from a fresh scan")
    cuts = set()
    for supplied, expected in zip(plan["candidates"], measured["candidates"]):
        decision = supplied.get("decision")
        if decision not in ("cut", "keep"):
            raise ValueError(f"{expected['id']}: a cut or keep decision is required")
        if decision == "cut":
            if expected["retain_segment"]:
                raise ValueError(f"{expected['id']}: segment-level metadata requires keeping this segment intact")
            cuts.add(expected["id"])
        expected["decision"] = decision
    if plan != measured:
        raise ValueError("review measurements, source inventory or policy differ from a fresh scan")
    return cuts


# Match a serialized opening tag, including quoted namespace declarations.
START_TAG = re.compile(rb"""<([^\s/>]+)(?:[^"'>]|"[^"]*"|'[^']*')*>""")


def split_document(root, cuts):
    """Insert segment boundaries without reparenting or reconciling XML namespaces."""
    boundaries = {}
    first_tails = {}
    for ti, track in enumerate(root.findall(NS + "trk"), 1):
        for si, segment in enumerate(track.findall(NS + "trkseg"), 1):
            for pi, point in enumerate(segment.findall(NS + "trkpt"), 1):
                if f"T{ti}.S{si}.P{pi}" in cuts:
                    first = segment not in first_tails
                    if first:
                        # Keep the original segment's own tail on its first fragment.
                        first_tails[segment] = escape(segment.tail or "").encode()
                        segment.tail = None
                    boundaries[point] = segment, first

    data = etree.tostring(root.getroottree(), encoding="UTF-8", xml_declaration=True)
    nodes = iter(root.iter("*"))
    parser = expat.ParserCreate()
    tags, pieces = {}, []
    offset = 0

    def start_element(_name, _attrs):
        nonlocal offset
        node = next(nodes)
        position = parser.CurrentByteIndex
        if node in first_tails:
            # Copy the actual lexical start tag. Namespace aliases used only in
            # QName-valued vendor attributes would disappear during a DOM move.
            tag = START_TAG.match(data, position)
            tags[node] = (b"</" + tag[1] + b">", tag[0])
        elif node in boundaries:
            segment, first = boundaries[node]
            closing, opening = tags[segment]
            pieces.extend((data[offset:position], closing, first_tails[segment] if first else b"", opening))
            offset = position

    parser.StartElementHandler = start_element
    parser.Parse(data, True)
    pieces.append(data[offset:])
    return b"".join(pieces)


def apply(args):
    plan = read_review(args.plan)
    data = args.source.read_bytes()
    root = parse(data)
    try:
        policy = plan["policy"]
        measured = analyze(root, data, policy["seconds"], policy["meters"], policy.get("match", "either"))
        if plan["format"] == LEGACY_FORMAT:
            # Legacy writers persisted a JSON number, sometimes without match.
            # Measure using that saved threshold before comparing the old shape.
            measured["format"] = LEGACY_FORMAT
            measured["policy"]["seconds"] = policy["seconds"]
            if "match" not in policy:
                del measured["policy"]["match"]
    except (KeyError, TypeError):
        raise ValueError("review has an invalid threshold policy") from None
    cuts = verify_review(plan, measured)
    if cuts:
        data = split_document(root, cuts)
    new_file(args.out, data)
    source_segments = sum(len(track["segments"]) for track in measured["tracks"])
    print(f"Exported {args.out} · {len(cuts)} cuts · {source_segments} → {source_segments + len(cuts)} segments")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    inspect = commands.add_parser("scan", help="measure adjacent points and write an auditable review file")
    inspect.add_argument("source", type=Path)
    inspect.add_argument("--seconds", default="300", help="flag gaps strictly over this decimal limit (default 300)")
    inspect.add_argument("--meters", type=float, default=500, help="flag distances strictly over this limit (default 500)")
    inspect.add_argument("--match", choices=("either", "both"), default="either",
                         help="require either or both positive thresholds; clock reversals are always listed")
    decide = commands.add_parser("review", help="record cut/keep decisions interactively or by edge ID")
    decide.add_argument("plan", type=Path)
    decide.add_argument("--cut", nargs="+", action="append", default=[], metavar="ID", help="start a segment at each listed point")
    decide.add_argument("--keep", nargs="+", action="append", default=[], metavar="ID")
    decide.add_argument("--keep-rest", action="store_true", help="mark all remaining undecided edges as keep")
    export = commands.add_parser("apply", help="verify decisions against the source and export GPX")
    export.add_argument("source", type=Path)
    export.add_argument("plan", type=Path)
    for p, fn in [(inspect, scan), (decide, review), (export, apply)]:
        p.add_argument("--out", "-o", type=Path, required=True, help="new destination filename")
        p.set_defaults(fn=fn)
    args = cli.parse_args()
    try:
        args.fn(args)
    except (ValueError, OSError, etree.XMLSyntaxError, EOFError, KeyError, TypeError, AttributeError) as exc:
        cli.exit(2, f"trace-breaks: {exc}\n")


if __name__ == "__main__":
    main()
