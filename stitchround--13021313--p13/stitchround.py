#!/usr/bin/env python3
"""Compile continuous single-crochet rounds. Python 3.9+, standard library."""
import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import re
import sys
import tempfile

from topology import close, make_stitch, work

MAX_STITCHES = 512
MAX_ROUNDS = 64


class PatternError(ValueError):
    def __init__(self, line, col, raw, message):
        super().__init__(f"line {line}, column {col}: {message}\n{raw}\n{' ' * (col-1)}^")


@dataclass
class Term:
    value: object
    col: int
    times: int
    repeat_col: int


class Expression:
    def __init__(self, raw, line, start, end):
        self.raw, self.line = raw, line
        self.tokens = [(m[0], start + m.start() + 1) for m in
                       re.finditer(r"[A-Za-z]+|[0-9]+|[^\s]", raw[start:end])]
        self.tokens.append(("", end + 1))
        self.i = 0

    def fail(self, msg):
        raise PatternError(self.line, self.tokens[self.i][1], self.raw, msg)

    def parse(self, depth=0):
        if depth > 12:
            self.fail("repeat groups may nest to 12 levels")
        terms = []
        while self.tokens[self.i][0] not in ("", ")"):
            word, col = self.tokens[self.i]
            if word == "(":
                self.i += 1
                value = self.parse(depth + 1)
                if self.tokens[self.i][0] != ")":
                    self.fail("expected closing ')'")
                self.i += 1
            elif word in ("sc", "inc", "dec"):
                self.i += 1
                value = word
            else:
                self.fail(f"expected sc, inc, dec or '('; found {word!r}")
            count, rep_col = 1, 0
            if self.tokens[self.i][0] == "*":
                rep_col = self.tokens[self.i][1]
                self.i += 1
                number = self.tokens[self.i][0]
                if not number.isascii() or not number.isdecimal() or len(number) > 3 or not 1 <= int(number) <= MAX_STITCHES:
                    self.fail(f"repeat count must be 1..{MAX_STITCHES}")
                count = int(number)
                self.i += 1
            terms.append(Term(value, col, count, rep_col))
        if not terms:
            self.fail("empty round or group")
        if depth == 0 and self.tokens[self.i][0]:
            self.fail("unmatched ')'")
        return terms


def expand(terms, repeats=()):
    for term in terms:
        for n in range(1, term.times + 1):
            context = repeats
            if term.repeat_col:
                context += ({"col": term.repeat_col, "iteration": n, "of": term.times},)
            if isinstance(term.value, str):
                yield term.value, term.col, context
            else:
                yield from expand(term.value, context)


def compile_pattern(text):
    doc = {"format": "stitchround-1", "title": "Untitled round study", "notes": [],
           "finish": "", "rounds": []}
    rounds = doc["rounds"]
    for line_no, raw in enumerate(text.splitlines(), 1):
        if len(raw) > 4096:
            raise PatternError(line_no, 1, raw[:60], "line exceeds 4096 characters")
        line = raw.partition("#")[0].rstrip()
        words = line.strip().split(maxsplit=1)
        if not words:
            continue
        def fail(col, reason):
            raise PatternError(line_no, col, raw, reason)
        head, rest = words[0], words[1] if len(words) == 2 else ""
        if head in ("title", "note", "finish"):
            if not rest:
                fail(1, f"{head} needs text")
            if head == "note":
                doc["notes"].append(rest)
            else:
                doc[head] = rest
            continue
        number = len(rounds) + 1
        if number > MAX_ROUNDS:
            fail(1, f"maximum {MAX_ROUNDS} rounds")
        if number == 1:
            m = re.fullmatch(r"\s*ring\s+([0-9]{1,3})", line)
            if m is None or not 1 <= int(m[1]) <= MAX_STITCHES:
                fail(1, f"start with ring N for 1..{MAX_STITCHES} sc into a magic ring")
            source = {"line": line_no, "col": line.index("ring")+1, "token": "ring", "repeats": []}
            stitches = [make_stitch(1, i+1, "ring", [], source) for i in range(int(m[1]))]
            expr, consumed = f"{len(stitches)} sc into a magic ring", 0
        else:
            m = re.match(r"\s*R([0-9]{1,3})\s*:\s*", line)
            if not m or int(m[1]) != number:
                fail(1, f"expected R{number}: followed by a stitch sequence")
            expr = line[m.end():]
            terms = Expression(raw, line_no, m.end(), len(line)).parse()
            previous = rounds[-1]["stitches"]
            stitches, consumed = [], 0
            for op, col, repeats in expand(terms):
                source = {"line": line_no, "col": col, "token": op, "repeats": list(repeats)}
                try:
                    consumed = work(number, previous, consumed, stitches, op, source)
                except ValueError as err:
                    context = " / ".join(f"{r['iteration']} of {r['of']}" for r in repeats)
                    fail(col, f"R{number} after {consumed}/{len(previous)} consumed: {err}"
                         + (f" (repeat {context})" if context else ""))
                if len(stitches) > MAX_STITCHES:
                    fail(col, f"round exceeds {MAX_STITCHES} stitches")
            if consumed < len(previous):
                fail(len(line)+1, f"R{number} ends after {consumed}/{len(previous)} consumed; "
                     f"unused {previous[consumed]['id']}..{previous[-1]['id']}")
        close(stitches)
        rounds.append({"round": number, "line": line_no, "expression": expr, "consumed": consumed,
                       "marker": stitches[0]["id"], "stitches": stitches})
    if not rounds:
        raise PatternError(1, 1, "", "missing foundation: ring N")
    return doc


def publish(source, dest, files):
    """Publish one immutable edition by renaming a complete sibling directory."""
    if dest.is_symlink():
        raise OSError("output folder is a symbolic link; choose a fresh output folder")
    for name in files:
        target = dest / name
        if target.exists() and source.samefile(target):
            raise OSError(f"output {name} aliases the source; choose a fresh output folder")

    def matches():
        for name, content in files.items():
            path = dest / name
            encoded = content.encode("utf-8")
            if (path.is_symlink() or not path.is_file() or path.stat().st_size != len(encoded)
                    or path.read_bytes() != encoded):
                return False
        return True

    if dest.exists():
        if not dest.is_dir():
            raise OSError("output must be a directory")
        if any(dest.iterdir()):
            if matches():
                return
            raise OSError("output folder already contains other work; choose a fresh -o folder")

    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".stitchround-", dir=dest.parent) as temporary:
        staged = Path(temporary) / "edition"
        staged.mkdir()
        for name, content in files.items():
            (staged / name).write_bytes(content.encode("utf-8"))
        try:
            staged.replace(dest)
        except OSError:
            # An identical concurrent edition may have won the rename race.
            if not matches():
                raise


def main(argv=None):
    from printwork import chart_svg, print_html, worksheet
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("-o", "--out", type=Path, default=Path("build"))
    args = parser.parse_args(argv)
    try:
        doc = compile_pattern(args.source.read_text(encoding="utf-8"))
        chart = chart_svg(doc)
        files = {"map.json": json.dumps(doc, ensure_ascii=False, indent=2) + "\n",
                 "worksheet.txt": worksheet(doc), "chart.svg": chart, "print.html": print_html(doc, chart)}
        publish(args.source, args.out, files)
    except (PatternError, OSError, UnicodeError) as err:
        print(f"{args.source.name}: {err}", file=sys.stderr)
        return 2
    print(f"{len(doc['rounds'])} rounds checked. Open {args.out / 'print.html'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
