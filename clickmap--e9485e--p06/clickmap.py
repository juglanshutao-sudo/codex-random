#!/usr/bin/env python3
"""Create, revise and deliver a bar-based rehearsal click score."""
import argparse
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

from render import export, rows
from score import meter_units, validate


def load(path):
    if path.stat().st_size > 1_000_000:
        raise ValueError("project exceeds 1 MB")
    data = json.loads(path.read_text(encoding="utf-8"))
    validate(data)
    return data


def require_new(path):
    if os.path.lexists(path):
        raise ValueError(f"destination exists: {path}. Choose a new revision or export directory")


def save(score, path):
    validate(score)
    require_new(path)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", delete=False) as handle:
        tmp = Path(handle.name)
        try:
            json.dump(score, handle, indent=2, ensure_ascii=False, allow_nan=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise
    try:
        os.link(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)
    print(f"Saved {path} · {len(score['sections'])} sections")


def section_options(command):
    command.add_argument("--name", help="rehearsal cue label")
    command.add_argument("--bars", type=int, help="number of measures")
    command.add_argument("--bpm", type=float, help="quarter notes per minute")
    command.add_argument("--meter", help="for example 7/8")
    command.add_argument("--groups", help="denominator units, for example 2+2+3")
    command.add_argument("--density", choices=("units", "groups"),
                         help="sound every denominator unit or just group boundaries")


def section_edit(part, args):
    old_meter = part.get("meter")
    fields = ("name", "bars", "bpm", "meter", "density")
    for key in fields:
        value = getattr(args, key)
        if value is not None:
            part[key] = value
    if args.groups is not None:
        try:
            part["groups"] = [int(i) for i in args.groups.split("+")]
        except ValueError as exc:
            raise ValueError("write groups as positive integers separated by +") from exc
    elif part["meter"] != old_meter:
        part["groups"] = [meter_units(part["meter"])[0]]


def section_index(number, parts):
    if not 1 <= number <= len(parts):
        raise ValueError(f"section index must be between 1 and {len(parts)}")
    return number - 1


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    actions = p.add_subparsers(dest="action", required=True)
    new = actions.add_parser("new", help="create an empty score")
    new.add_argument("output", type=Path)
    new.add_argument("--title", required=True)
    new.add_argument("--count-in", type=int, default=1)
    for name, desc in (("add", "append a section"), ("set", "edit a numbered section"),
                       ("remove", "remove a section"), ("move", "move a section to a new position"),
                       ("settings", "change title or count-in"), ("extract", "save a repeatable rehearsal range"), ("show", "read score and preview cue times"),
                       ("render", "export WAV, MIDI and cue list to a new directory")):
        command = actions.add_parser(name, help=desc)
        command.add_argument("project", type=Path)
        if name != "show":
            command.add_argument("output", type=Path, help="new destination (prior revisions stay available)")
        if name in ("set", "remove", "move"):
            command.add_argument("index", type=int, help="section number, counting from 1")
        if name == "move":
            command.add_argument("position", type=int, help="new section number")
        if name in ("add", "set"):
            section_options(command)
        if name == "extract":
            command.add_argument("first", type=int, help="first section, inclusive")
            command.add_argument("last", type=int, help="last section, inclusive")
            command.add_argument("--repeat", type=int, default=1, help="number of passes")
            command.add_argument("--count-in", type=int, help="lead-in bars before the first pass")
        if name == "settings":
            command.add_argument("--title")
            command.add_argument("--count-in", type=int)
        if name == "render":
            command.add_argument("--rate", type=int, choices=(44100, 48000), default=48000)
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    if args.action == "new":
        save({"version": 1, "title": args.title, "count_in": args.count_in, "sections": []}, args.output)
        return
    score = load(args.project)
    parts = score["sections"]
    if args.action == "show":
        print(f"{score['title']} · {len(parts)} sections · count-in {score['count_in']} bars")
        print("section  cue                    bar    bars   meter  groups  qBPM  density     seconds")
        for offset, r in enumerate(rows(score, 48000), 1):
            index = offset - int(bool(score["count_in"]))
            section = str(index) if index else "pre"
            print(f"{section:>7}  {r['name']:<21} {r['start_bar']:>4} {r['bars']:>7} {r['meter']:>7} {r['groups']:>7} "
                  f"{r['quarter_bpm']:>5g}  {r['density']:<7} {r['seconds']:>11}")
        return
    if args.action == "render":
        require_new(args.output)
        stage = Path(tempfile.mkdtemp(prefix=".clickmap-", dir=args.output.parent))
        try:
            frames = export(score, stage, args.rate)
            stage.rename(args.output)
        finally:
            if stage.exists():
                shutil.rmtree(stage)
        print(f"Rendered {args.output} · {frames} frames at {args.rate} Hz · {frames/args.rate:.3f} s")
        return
    if args.action == "add":
        part = dict(name=f"Section {len(parts)+1}", bars=4, bpm=120, meter="4/4", groups=[4], density="units")
        section_edit(part, args)
        parts.append(part)
    elif args.action == "set":
        section_edit(parts[section_index(args.index, parts)], args)
    elif args.action == "remove":
        parts.pop(section_index(args.index, parts))
    elif args.action == "move":
        destination = section_index(args.position, parts)
        part = parts.pop(section_index(args.index, parts))
        parts.insert(destination, part)
    elif args.action == "extract":
        first = section_index(args.first, parts)
        last = section_index(args.last, parts)
        if first > last or args.repeat < 1 or (last-first+1)*args.repeat > 256:
            raise ValueError("choose an ascending range and 1–256 resulting sections")
        score["sections"] = parts[first:last+1] * args.repeat
        if args.count_in is not None:
            score["count_in"] = args.count_in
    elif args.action == "settings":
        if args.title is not None:
            score["title"] = args.title
        if args.count_in is not None:
            score["count_in"] = args.count_in
    save(score, args.output)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, RecursionError) as exc:
        print(f"ClickMap: {exc}", file=sys.stderr)
        sys.exit(2)
