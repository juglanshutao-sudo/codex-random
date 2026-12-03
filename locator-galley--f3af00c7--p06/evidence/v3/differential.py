"""Compare the CLI with an unstyled, separately executed MakeIndex."""
from pathlib import Path
from collections import Counter
import json
import random
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]


def native_leaves(text):
    stack = []
    result = []
    current = ""
    # The test corpus uses titles without commas. Keep literal TeX commands.
    for row in text.splitlines() + [r"\end{theindex}"]:
        match = re.match(r"^\s*\\((?:sub){0,2}item) (.*)", row)
        if match or row in (r"\end{theindex}", ""):
            if current:
                title, sep, locators = current.partition(", ")
                stack[depth:] = [title]
                if sep:
                    result.append((tuple(stack), locators))
                current = ""
            if match:
                depth = match[1].count("sub")
                current = match[2]
        elif row[:1].isspace() and row.strip() != r"\indexspace":
            current = current.rstrip() + " " + row.strip()
    return result


def galley_leaves(entries):
    pairs = []
    for term in entries:
        pages = []
        previous_group = None
        for loc in term["locators"]:
            value = loc["first"]
            if loc["last"] != value:
                value += "--" + loc["last"]
            group = loc["style_group"]
            if group is not None and group == previous_group:
                pages[-1] = pages[-1][:-1] + ", " + value + "}"
                continue
            previous_group = group
            if loc["style"]:
                value = "\\" + loc["style"] + "{" + value + "}"
            pages.append(value)
        path = tuple(level["display"] or level["sort"] for level in term["levels"])
        pairs.append((path, ", ".join(pages)))
    return pairs


def compare(source, tmp):
    tmp.joinpath("paper.idx").write_text(source)
    for flags in [[], ["-r"]]:
        subprocess.run(["makeindex", *flags, "paper.idx"], cwd=tmp, check=True, capture_output=True)
        oracle = native_leaves(tmp.joinpath("paper.ind").read_text())
        out = subprocess.check_output([sys.executable, "-B", str(ROOT / "galley.py"),
                                      *flags, "--json", "paper.idx"], cwd=tmp)
        data = json.loads(out)
        actual = galley_leaves(data["entries"])
        assert actual == oracle, (flags, actual, oracle)
        assert not data["diagnostics"], data["diagnostics"]
        coverage = Counter(line for e in data["entries"] for loc in e["locators"] for line in loc["lines"])
        assert coverage == Counter(range(1, len(source.splitlines()) + 1)), coverage


def corpus(seed):
    rng = random.Random(seed)
    keys = [r'z@Twin', r'a@Twin', r'letter"!@Letter"!form', r'middle!X@\normalfont Note',
            'layers!middle!leaf', 'compound', 'ranges', 'front', 'case|textbf']
    streams = [[(k, str(p)) for p in [1, 2, 3, 6, 7, 7, 12]] for k in keys]
    streams[5] = [('compound', f'2-{p}') for p in [3, 4, 5, 8]]
    streams[6] = [('ranges', '4'), ('ranges|(', '5'), ('ranges', '7'), ('ranges|)', '11'), ('ranges', '12')]
    streams[7] = [('front', p) for p in ['ii', 'iii', 'iv', 'v', '3']]
    rows = []
    while streams:
        stream = rng.choice(streams)
        key, page = stream.pop(0)
        rows.append("\\indexentry{" + key + "}{" + page + "}")
        if not stream:
            streams.remove(stream)
    return "\n".join(rows) + "\n"


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        compare((ROOT / "evidence/v3/paper-order.idx").read_text(), tmp)
        print("paper-order.idx: identical group order, print tokens and full row coverage in 2 modes")
        for seed in range(12):
            compare(corpus(seed), tmp)
            print(f"seed {seed:02}: matched unstyled MakeIndex and covered every input line exactly once in 2 modes")
    print("26/26 comparisons passed")
