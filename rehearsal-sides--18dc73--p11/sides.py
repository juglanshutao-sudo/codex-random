#!/usr/bin/env python3
"""Make rehearsal sides from a local UTF-8 Fountain draft."""
import argparse
import hashlib
import json
import re
import shutil
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from sheet import render


@dataclass
class Voice:
    role: str
    label: str
    cue_line: int
    body: list


@dataclass
class Scene:
    number: str
    heading: str
    start: int
    # A gap (None) prevents a cue or simultaneous pair crossing an action.
    turns: list = field(default_factory=list)


SCENE = re.compile(r"^(?:INT\./EXT|INT/EXT|INT|EXT|EST|I/E)(?=[.\s])", re.I)
NUMBER = re.compile(r"\s+#([\w.-]+)#$")
EXTENSIONS = re.compile(r"(?:\s*\([^()]*\))+$")
HIDDEN = re.compile(r"\[\[|/\*")


def key(name):
    return " ".join(name.casefold().split())


def visible_lines(lines, warn):
    """Remove production notes first. Never store hidden bytes in an export."""
    closing = None
    start = 0
    for n, line in enumerate(lines, 1):
        visible = []
        offset = 0
        while offset < len(line):
            if closing:
                end = line.find(closing, offset)
                if end == -1:
                    break
                offset = end + len(closing)
                closing = None
            else:
                opener = HIDDEN.search(line, offset)
                if not opener:
                    visible.append(line[offset:])
                    break
                visible.append(line[offset:opener.start()])
                start = n
                closing = "]]" if opener.group() == "[[" else "*/"
                offset = opener.end()
        yield n, "".join(visible)
    if closing:
        warn(start, "unclosed_note", "Unclosed note or boneyard. Remainder of draft withheld.")


def paragraphs(lines):
    paragraph = []
    for n, line in lines:
        if line.strip():
            paragraph.append((n, line))
        elif paragraph:
            yield paragraph
            paragraph = []
    if paragraph:
        yield paragraph


def parse(lines):
    scenes = []
    warnings = []

    def warn(line, code, message):
        warnings.append(dict(line=line, code=code, message=message))

    for chunk in paragraphs(visible_lines(lines, warn)):
        n, raw = chunk[0]
        first = raw.strip()
        forced_heading = len(first) > 1 and first[0] == "." and first[1].isalnum()
        if SCENE.match(first) or forced_heading:
            if len(chunk) != 1:
                raise ValueError(f"L{n}: scene heading must have a blank line after it.")
            heading = first[1:] if forced_heading else first
            match = NUMBER.search(heading)
            number = match[1] if match else str(len(scenes) + 1)
            if any(key(s.number) == key(number) for s in scenes):
                raise ValueError(f"L{n}: scene ID {number!r} repeats. Give each scene a unique #ID#.")
            scenes.append(Scene(number, heading[:match.start()] if match else heading, n))
            continue
        if not scenes:
            continue
        turns = scenes[-1].turns

        def gap():
            if turns and turns[-1] is not None:
                turns.append(None)

        if first.startswith(("!", "#", "=", ">", "~", "\\")) or first.endswith("TO:"):
            gap()
            continue
        dual = first.endswith("^")
        label = first.removesuffix("^").rstrip()
        forced = label.startswith("@")
        if forced:
            label = label[1:].strip()
        name = EXTENSIONS.sub("", label).strip()
        if not name or (not forced and not name.isupper()):
            gap()
            continue
        if len(chunk) == 1:
            if forced or dual:
                warn(n, "empty_voice", "Character cue has no dialogue. Block withheld.")
            gap()
            continue
        if not forced and len(name.split()) > 1:
            warn(n, "ambiguous_caps", "Uppercase phrase could be action. Use @ for a character or ! for action. Block withheld.")
            gap()
            continue
        if any(s.strip().startswith(("~", "!", "@", "#", "=", ">")) for _, s in chunk[1:]):
            warn(n, "mixed_elements", "Mixed structural markers inside dialogue. Separate blocks with a blank line. Block withheld.")
            gap()
            continue
        body = [dict(line=line, text=s, kind=("direction" if s.strip().startswith("(")
                 and s.strip().endswith(")") else "spoken")) for line, s in chunk[1:]]
        if all(item["kind"] == "direction" for item in body):
            warn(n, "no_spoken_line", "Direction-only block withheld.")
            gap()
            continue
        voice = Voice(name, label, n, body)
        if dual and turns and turns[-1] is not None and len(turns[-1]) == 1:
            turns[-1].append(voice)
        else:
            if dual:
                warn(n, "unpaired_dual", "No adjacent unpaired voice. Read this block as solo pending review.")
                gap()
            turns.append([voice])
    if not scenes:
        raise ValueError("No scenes found. Use INT./EXT. or a forced .Heading with blank lines.")
    return scenes, sorted(warnings, key=lambda w: w["line"])


def inventory(scenes):
    cast = {}
    for scene in scenes:
        for turn in scene.turns:
            for voice in turn or []:
                cast.setdefault(key(voice.role), voice.role)
    return cast


def excerpt(voice, purpose):
    body = voice.body
    if purpose == "cue":
        body = [next(row for row in reversed(body) if row["kind"] == "spoken")]
    return dict(purpose=purpose, speaker=voice.label, cue_line=voice.cue_line, lines=body)


def packet(scenes, role, ids):
    cast = inventory(scenes)
    if key(role) not in cast:
        raise ValueError(f"Unknown role {role!r}. Run inspect to list characters.")
    numbers = {key(s.number) for s in scenes}
    unknown = set(ids) - numbers
    if unknown:
        raise ValueError("Unknown scene IDs: " + ", ".join(sorted(unknown)))
    pages = []
    for scene in scenes:
        if ids and key(scene.number) not in ids:
            continue
        beats = []
        for i, turn in enumerate(scene.turns):
            if not turn or not any(key(v.role) == key(role) for v in turn):
                continue
            previous = scene.turns[i-1] if i else None
            # A just-printed target turn is already on the page in its entirety.
            cues = []
            if previous and all(key(v.role) != key(role) for v in previous):
                cues = [excerpt(v, "cue") for v in previous]
            voices = [excerpt(v, "role" if key(v.role) == key(role) else "together") for v in turn]
            beats.append(dict(cues=cues, voices=voices))
        if beats:
            pages.append(dict(scene=scene.number, heading=scene.heading, line=scene.start, beats=beats))
    if not pages:
        raise ValueError("The selected character has no dialogue in these scenes.")
    return cast[key(role)], pages


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("inspect", help="list characters, scene IDs and draft warnings")
    export = commands.add_parser("export", help="create a new folder for printable sides and source index")
    for cmd in (check, export):
        cmd.add_argument("draft", type=Path)
    export.add_argument("--role", required=True)
    export.add_argument("--scenes", help="comma-separated scene IDs, in any order (default: all)")
    export.add_argument("--out", type=Path, required=True, help="new output directory")
    args = parser.parse_args()
    try:
        raw = args.draft.read_bytes()
        scenes, warnings = parse(raw.decode("utf-8-sig").splitlines())
        cast = inventory(scenes)
        for w in warnings:
            print("L{line} [{code}] {message}".format(**w), file=sys.stderr)
        if args.command == "inspect":
            for scene in scenes:
                print(f"{scene.number}\tL{scene.start}\t{scene.heading}")
            print("Characters: " + ", ".join(cast.values()))
            return
        ids = [] if args.scenes is None else [key(x) for x in args.scenes.split(",")]
        role, pages = packet(scenes, args.role, ids)
        index = dict(schema=1, source=args.draft.name, sha256=hashlib.sha256(raw).hexdigest(),
                     role=role, pages=pages)
        if args.out.exists():
            raise ValueError(f"Output already exists: {args.out}. Choose a new folder.")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        tmp = Path(tempfile.mkdtemp(prefix=".sides-", dir=args.out.parent))
        try:
            (tmp / "sides.html").write_text(render(index), encoding="utf-8")
            (tmp / "index.json").write_text(json.dumps(index, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            tmp.rename(args.out)
        finally:
            if tmp.exists():
                shutil.rmtree(tmp)
        print(f"{role} | {len(pages)} scenes | {args.out / 'sides.html'}")
    except (OSError, UnicodeError, ValueError) as err:
        parser.exit(2, f"sides: {err}\n")


if __name__ == "__main__":
    main()
