#!/usr/bin/env python3
"""Footfall Press — constrained verse authoring, proof and export."""
import argparse
import json
import os
import re
import string
from pathlib import Path
import sys
import tempfile

from learning import fit
from manuscript import canonical, fingerprint, read, require
from repairs import apply_repair, diagnose
from stanza import Stanza, compose


def verify(stanza, edition):
    require(isinstance(edition, dict) and edition.get("format") == "footfall-1", "unrecognized edition")
    require(edition.get("source_sha256") == fingerprint(stanza.source), "source fingerprint mismatch")
    replay = compose(stanza, edition.get("seed"), edition.get("count"))
    require(canonical(edition) == canonical(replay), "edition differs from seeded replay")
    # A direct lexical scan is independent of the inside recurrence.
    banks = stanza.source["lexicon"]
    for poem in edition["poems"]:
        binding = {}
        for line, spec, label in zip(poem["lines"], stanza.lines, stanza.scheme):
            words = [banks[w["bank"]][w["entry"]] for w in line["words"]]
            scan = "".join(word["stress"] for word in words)
            family = words[-1].get("rhyme")
            require(scan == spec["meter"] and family == line["rhyme"], "scansion mismatch")
            require(binding.setdefault(label, family) == family, "inconsistent repeated rhyme")
        require(len(set(binding.values())) == len(binding), "different letters share a rhyme")
    return len(stanza.lines) * edition["count"]


def markdown_text(text):
    # Prose parsers fold repeated spaces. A code span retains authored spacing.
    if "  " in text:
        return code_span(text)
    return "".join("\\" + ch if ch in string.punctuation else ch for ch in text)


def code_span(text):
    longest = max((len(run) for run in re.findall(r"`+", text)), default=0)
    fence = "`" * (longest + 1)
    touches_fence = text.startswith(("`", " ")) or text.endswith(("`", " "))
    padding = " " if text.strip(" ") and touches_fence else ""
    return fence + padding + text + padding + fence


def render(edition):
    count = edition["count"]
    noun = "poem" if count == 1 else "poems"
    rows = [f"# {markdown_text(edition['title'])}", "",
            f"Seed {code_span(edition['seed'])} · {count} {noun}", ""]
    for number, poem in enumerate(edition["poems"], 1):
        rows.extend([f"## {number}", ""])
        for line in poem["lines"]:
            rows.append(markdown_text(line["text"]) + "  ")
        rows.extend(["", "| Line | Spoken units | Scheme | Rhyme |", "|---:|---|:---:|---|"])
        for i, line in enumerate(poem["lines"], 1):
            scan = " · ".join(w["stress"] for w in line["words"])
            rows.append(f"| {i} | `{scan}` | {line['label']} | {line['rhyme']} |")
        rows.extend(["", f"Draw `{poem['rank']}` of `{edition['stanza_mass']}` (zero-based).", ""])
    rows.append(f"Source SHA-256 `{edition['source_sha256']}`")
    return "\n".join(rows) + "\n"


def output(destination, contents, inputs):
    if destination is None:
        sys.stdout.write(contents)
        return
    path = Path(destination)
    require(all(path.resolve() != Path(p).resolve() for p in inputs), "output would overwrite an input")
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(contents)
            f.flush()
            f.close()
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest="action", required=True)
    for name, help_text in [("inspect", "inspect line and full stanza masses"),
                            ("compose", "draw and save a traceable edition"),
                            ("diagnose", "find viable one-edit changes at a selected line"),
                            ("fit", "learn one word bank from a split author corpus"),
                            ("verify", "replay and independently scan a saved edition"),
                            ("render", "read an edition and export a Markdown chapbook")]:
        cmd = subs.add_parser(name, help=help_text)
        cmd.add_argument("source", help="author's manuscript JSON")
        if name == "compose":
            cmd.add_argument("--seed", required=True)
            cmd.add_argument("--count", default=3, type=int)
        if name == "diagnose":
            cmd.add_argument("--line", type=int, required=True, help="line number (1-based)")
            cmd.add_argument("--apply", type=int, help="write the selected repair (1-based id)")
            cmd.add_argument("--out", help="destination of the edited manuscript")
        if name == "fit":
            cmd.add_argument("corpus", help="training and held-out lines")
            cmd.add_argument("--out", required=True, help="save the fitted manuscript")
        if name in ("verify", "render"):
            cmd.add_argument("edition")
        if name in ("compose", "render"):
            cmd.add_argument("--out", help="output file; defaults to stdout")
    args = p.parse_args(argv)
    try:
        stanza = Stanza(read(args.source))
        if args.action == "diagnose":
            require((args.apply is None) == (args.out is None), "--apply and --out must be used together")
            report = diagnose(stanza, args.line)
            if args.apply is not None:
                revised = apply_repair(stanza.source, report, args.apply)
                output(args.out, json.dumps(revised, ensure_ascii=False, indent=2) + "\n", [args.source])
            print(json.dumps(report, ensure_ascii=False, indent=2))
            return 0
        if args.action == "fit":
            fitted, metrics = fit(stanza.source, read(args.corpus))
            output(args.out, json.dumps(fitted, ensure_ascii=False, indent=2) + "\n", [args.source, args.corpus])
            print(json.dumps(metrics, ensure_ascii=False, indent=2))
            return 0
        if args.action == "inspect":
            print(json.dumps(stanza.inspect(), ensure_ascii=False, indent=2))
            return 0 if stanza.mass else 2
        if args.action == "compose":
            edition = compose(stanza, args.seed, args.count)
            output(args.out, json.dumps(edition, ensure_ascii=False, indent=2) + "\n", [args.source])
        else:
            edition = read(args.edition)
            lines = verify(stanza, edition)
            if args.action == "render":
                output(args.out, render(edition), [args.source, args.edition])
            else:
                poem_unit = "poem" if edition["count"] == 1 else "poems"
                line_unit = "line" if lines == 1 else "lines"
                print(f"Verified {edition['count']} {poem_unit}, {lines} {line_unit}, source {edition['source_sha256']}")
        return 0
    except (ValueError, OSError, RecursionError) as exc:
        print(f"footfall: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
