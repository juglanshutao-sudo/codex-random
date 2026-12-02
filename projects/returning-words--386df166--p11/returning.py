#!/usr/bin/env python3
"""Returning Words: a manuscript-first sestina desk."""
import argparse
import html
import json
import re
import sys
import unicodedata
from pathlib import Path

MAGIC = "#!returning-words/1"
LETTERS = "ABCDEF"
GROUPS = ("1", "2", "3", "4", "5", "6", "envoi")
DEFAULT = ["BE", "DC", "FA"]
WORD = r"[^\W_]+(?:['-][^\W_]+)*"
PHRASE = re.compile(rf"{WORD}(?:[ \t]+{WORD})*")
TRANS = str.maketrans({"’": "'", "‘": "'", "‐": "-", "‑": "-"})
GAP = "⟦write⟧"


def fold(s):
    return unicodedata.normalize("NFC", s).translate(TRANS).casefold()


def form():
    order = LETTERS
    rows = []
    for _ in range(6):
        rows.append(order)
        order = "".join(order[i] for i in (5, 0, 4, 1, 3, 2))
    return rows


def slots(spec):
    for number, row in zip(GROUPS, form()):
        yield number, list(row)
    yield "envoi", spec["envoi"]


def lexicon(spec):
    if not isinstance(spec, dict):
        raise ValueError("metadata must be a JSON object")
    title = spec.get("title")
    lang = spec.get("lang", "en")
    if not isinstance(lang, str) or not re.fullmatch(r"[a-zA-Z]{2,8}(?:-[a-zA-Z0-9]{1,8})*", lang):
        raise ValueError("lang must be a language tag such as en or fr-CA")
    words = spec.get("words")
    if not isinstance(title, str) or not title.strip() or len(title.splitlines()) != 1:
        raise ValueError("give the poem a one-line title")
    if not isinstance(words, list) or len(words) != 6:
        raise ValueError("words must list the six expressions A through F")
    pairs = spec.get("envoi")
    if (not isinstance(pairs, list) or len(pairs) != 3 or
            not all(isinstance(p, str) and len(p) == 2 for p in pairs) or
            sorted("".join(pairs)) != list(LETTERS)):
        raise ValueError("envoi needs three interior/end pairs using ABCDEF exactly once")
    variants = spec.get("variants", {})
    if not isinstance(variants, dict) or any(k not in list(LETTERS) for k in variants):
        raise ValueError("variants must map letters A–F to lists of spellings")
    result = {}
    owners = {}
    for key, word in zip(LETTERS, words):
        others = variants.get(key, [])
        if not isinstance(others, list):
            raise ValueError(f"variants for {key} must be a list")
        result[key] = []
        for entry in [word, *others]:
            if not isinstance(entry, str) or not PHRASE.fullmatch(fold(entry)):
                raise ValueError(f"{key} needs words separated by spaces, got {entry!r}")
            value = " ".join(fold(entry).split())
            if value in owners:
                raise ValueError(f"{entry!r} already belongs to {owners[value]}")
            owners[value] = key
            result[key].append(value)
    return result


def read_draft(path):
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    if len(lines) < 2 or lines[0] != MAGIC:
        raise ValueError("missing #!returning-words/1 header")
    def distinct(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate metadata key {key!r}")
            result[key] = value
        return result

    spec = json.loads(lines[1], object_pairs_hook=distinct)
    lexicon(spec)
    groups = {}
    group = None
    for source, line in enumerate(lines[2:], 3):
        if line.startswith("%% "):
            group = line[3:]
            if group not in GROUPS or group in groups:
                raise ValueError(f"source {source}: unknown or repeated section {group!r}")
            groups[group] = []
        elif line.strip():
            if group is None:
                raise ValueError(f"source {source}: verse before first section")
            groups[group].append((source, line))
    if tuple(groups) != GROUPS:
        raise ValueError("sections must appear as %% 1 through %% 6, then %% envoi")
    return spec, groups


def trim_end(line):
    end = len(line)
    while end and (line[end - 1].isspace() or unicodedata.category(line[end - 1]).startswith("P")):
        end -= 1
    return line[:end]


def occurrences(text, spellings, terminal=False):
    for spelling in spellings:
        body = r"[ \t]+".join(map(re.escape, spelling.split()))
        # A letter next to an internal apostrophe or hyphen belongs to its word.
        rule = rf"(?<!\w)(?<!\w['-]){body}(?!\w)(?!['-]\w)"
        for m in re.finditer(rule, text):
            if not terminal or m.end() == len(text):
                yield m.start(), m.end(), spelling


def proof(spec, groups):
    dictionary = lexicon(spec)
    errors, variants = [], []
    for group, row in slots(spec):
        lines = groups[group]
        if len(lines) != len(row):
            errors.append(f"§{group}: expected {len(row)} lines, found {len(lines)}")
        for index, (keypair, (source, line)) in enumerate(zip(row, lines), 1):
            location = f"§{group}.{index} [source {source}]"
            if GAP in line:
                errors.append(f"{location} unfinished writing prompt")
                continue
            text = trim_end(fold(line))
            key = keypair[-1]
            match = next(occurrences(text, dictionary[key], True), None)
            if match is None:
                errors.append(f"{location} end {key} requires {dictionary[key][0]!r}; found …{line[-34:]}")
            else:
                if match[2] != dictionary[key][0]:
                    variants.append(f"{location} end {key} uses {match[2]!r}")
            if len(keypair) == 2:
                key = keypair[0]
                interior = text[:match[0]] if match else text
                hit = next(occurrences(interior, dictionary[key]), None)
                if hit is None:
                    errors.append(f"{location} interior {key} requires {dictionary[key][0]!r}")
                elif hit[2] != dictionary[key][0]:
                    variants.append(f"{location} interior {key} uses {hit[2]!r}")
    return errors, variants


def manuscript(spec, groups):
    lines = [MAGIC, json.dumps(spec, ensure_ascii=False)]
    for group in GROUPS:
        lines.extend(["", f"%% {group}", *groups[group]])
    return "\n".join(lines) + "\n"


def restore(spec, reading_path):
    # The clean edition uses a blank line between title and stanzas. Keep all
    # verse indentation; discard only the empty lines that separate sections.
    blocks = []
    block = []
    for line in reading_path.read_text(encoding="utf-8-sig").splitlines():
        if line.strip():
            if line.startswith("%% "):
                raise ValueError("a reading-copy line cannot start with the reserved %% section marker")
            block.append(line)
        elif block:
            blocks.append(block)
            block = []
    if block:
        blocks.append(block)
    if len(blocks) != 8 or len(blocks[0]) != 1:
        raise ValueError("reading copy needs a one-line title and seven blank-separated stanzas")
    revised = dict(spec, title=blocks[0][0])
    lexicon(revised)
    return manuscript(revised, dict(zip(GROUPS, blocks[1:])))


def compare(spec, groups, other_path, letter):
    revised, after = read_draft(other_path)
    if revised["words"] != spec["words"] or revised["envoi"] != spec["envoi"]:
        raise ValueError("collation requires the same six words and envoi order")
    if spec["title"] != revised["title"]:
        print(f"Title  − {spec['title']}\n       + {revised['title']}")
    changes = 0
    for group, row in slots(spec):
        old, new = groups[group], after[group]
        if len(old) != len(row) or len(new) != len(row):
            raise ValueError(f"§{group}: restore the expected line count before collating by position")
        for idx, (pair, (_, before), (_, current)) in enumerate(zip(row, old, new), 1):
            if before != current and (letter is None or letter in pair):
                print(f"§{group}.{idx}  {pair}\n  − {before}\n  + {current}")
                changes += 1
    print(f"{changes} changed verse lines" + (f" in the {letter} route" if letter else ""))


def scaffold(spec):
    words = dict(zip(LETTERS, spec["words"]))
    groups = {g: [" ".join([GAP, *(words[k] for k in pair)]) for pair in row]
              for g, row in slots(spec)}
    return manuscript(spec, groups)


def edition(spec, groups, fmt):
    stanzas = [[line for _, line in groups[g]] for g in GROUPS]
    title = spec["title"]
    if fmt == "txt":
        return title + "\n\n" + "\n\n".join("\n".join(s) for s in stanzas) + "\n"
    esc = html.escape
    blocks = "".join("<section>" + "".join(f"<div>{esc(line)}</div>" for line in s) + "</section>" for s in stanzas)
    return f"""<!doctype html>
<html lang="{esc(spec.get('lang', 'en'))}"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<style>
:root{{color-scheme:light}}body{{background:#f8f5ec;color:#242828;margin:0}}
main{{max-width:43rem;padding:clamp(1rem,6vw,5rem);margin:auto}}
h1{{font:normal clamp(2.5rem,7vw,5rem)/1.05 Georgia,serif;border-top:4px double #68695f;padding-top:.4em;margin:0 0 .65em}}
section{{font:clamp(1rem,2.25vw,1.2rem)/1.6 Georgia,serif;margin:1.45em 0;break-inside:avoid}}
section div{{padding-left:1.5em;text-indent:-1.5em;white-space:pre-wrap;overflow-wrap:anywhere}}
@media print{{body{{background:white}}main{{padding:0}}section{{font-size:12pt}}h1{{font-size:32pt}}}}
</style><main><h1>{esc(title)}</h1>{blocks}</main></html>
"""


def write_new(path, data):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(data)


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="cmd", required=True)
    new = commands.add_parser("new", help="create an editable 39-line manuscript")
    new.add_argument("path", type=Path)
    new.add_argument("--title", required=True)
    new.add_argument("--lang", default="en", help="language tag for the reading edition")
    new.add_argument("--words", nargs=6, required=True)
    new.add_argument("--envoi", nargs=3, default=DEFAULT, metavar="PAIR")
    for name, helptext in (("score", "show the end-word route"), ("proof", "check the draft"),
                           ("trace", "read one returning word across the poem"),
                           ("export", "typeset a checked manuscript"),
                           ("restore", "bring an edited plain-text reading copy back into a draft"),
                           ("collate", "compare two drafts line by line on the same route")):
        cmd = commands.add_parser(name, help=helptext)
        cmd.add_argument("path", type=Path)
        if name == "restore":
            cmd.add_argument("reading", type=Path, help="edited plain-text edition")
            cmd.add_argument("output", type=Path, help="new draft; original preserved")
        if name == "collate":
            cmd.add_argument("revised", type=Path)
            cmd.add_argument("--letter", choices=list(LETTERS), help="compare only this route")
        if name == "trace":
            cmd.add_argument("letter", choices=list(LETTERS))
        if name == "export":
            cmd.add_argument("output", type=Path)
            cmd.add_argument("--format", choices=("txt","html"), required=True)
    args = parser.parse_args()
    if args.cmd == "new":
        spec = dict(title=args.title, lang=args.lang, words=args.words, envoi=args.envoi, variants={})
        lexicon(spec)
        write_new(args.path, scaffold(spec))
        return 0
    spec, groups = read_draft(args.path)
    if args.cmd == "restore":
        write_new(args.output, restore(spec, args.reading))
        return 0
    if args.cmd == "collate":
        compare(spec, groups, args.revised, args.letter)
        return 0
    if args.cmd == "score":
        print("   ".join(f"{k} {w}" for k, w in zip(LETTERS, spec["words"])))
        for g, row in slots(spec):
            print(f"§{g:<5}  {'  '.join(row)}")
        return 0
    if args.cmd == "trace":
        for group, row in slots(spec):
            for idx, pair in enumerate(row):
                if args.letter in pair:
                    line = groups[group][idx][1] if idx < len(groups[group]) else "[missing]"
                    role = "end" if args.letter == pair[-1] else "interior"
                    print(f"§{group}.{idx+1}  {role:<8}  {line}")
        return 0
    errors, variants = proof(spec, groups)
    for note in variants:
        print("VARIANT", note, file=sys.stderr)
    for note in errors:
        print("ERROR", note, file=sys.stderr)
    if errors:
        return 1
    if args.cmd == "proof":
        print(f"39 lines · 42 required placements · {len(variants)} declared variant uses")
    else:
        write_new(args.output, edition(spec, groups, args.format))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(run())
    except (ValueError, OSError) as exc:
        print(f"returning: {exc}", file=sys.stderr)
        sys.exit(2)
