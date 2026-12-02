"""Compare every fixture count with gcov's independent run of both shard commands."""
import argparse
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def extract_gcov(path):
    lines, edges, functions = {}, {}, {}
    line = None
    for row in path.read_text().splitlines():
        src = re.match(r"\s*([0-9]+\*?|#####):\s*([1-9][0-9]*):", row)
        if src:
            value, line = src.groups()
            line = int(line)
            lines[line] = 0 if value == "#####" else int(value.rstrip("*"))
        branch = re.match(r"branch\s+(\d+) (?:taken (\d+)|never executed)", row)
        if branch:
            number, count = branch.groups()
            edges[line, int(number)] = int(count) if count else None
        function = re.match(r"function (\w+) called (\d+)", row)
        if function:
            functions[function[1]] = int(function[2])
    return lines, edges, functions


def extract_info(path):
    lines, edges, funcs = {}, {}, {}
    for row in path.read_text().splitlines():
        tag, _, payload = row.partition(":")
        parts = payload.split(",")
        if tag == "DA":
            lines[int(parts[0])] = int(parts[1])
        elif tag == "BRDA":
            line, _, branch, count = parts
            edges[int(line), int(branch)] = None if count == "-" else int(count)
        elif tag == "FNDA":
            funcs[parts[1]] = int(parts[0])
    return lines, edges, funcs


def check(label, expected, actual):
    if expected != actual:
        raise SystemExit(f"{label} mismatch\nexpected {expected}\nactual {actual}")
    print(f"{label} agrees at {len(expected)} positions")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("capture", type=Path, nargs="?", default=ROOT / "evidence/capture")
    ap.add_argument("--merged", type=Path)
    args = ap.parse_args()
    combined = extract_gcov(args.capture / "combined.gcov")
    tables = [Counter(), Counter(), Counter()]
    for name in [p.name.removesuffix(".raw.info") for p in sorted(args.capture.glob("*.raw.info"))]:
        gcc = extract_gcov(args.capture / f"{name}.gcov")
        raw = extract_info(args.capture / f"{name}.raw.info")
        check(name + " exporter line count", gcc[0], raw[0])
        check(name + " exporter function count", gcc[2], raw[2])
        check(name + " exporter numeric branch counts", {k: v or 0 for k, v in gcc[1].items()},
              {k: v or 0 for k, v in raw[1].items()})
        print(name, "gcov explicit zero exported as '-' at",
              [k for k in gcc[1] if gcc[1][k] == 0 and raw[1][k] is None])
        for acc, values in zip(tables, raw):
            acc.update({k: v or 0 for k, v in values.items()})
    for name, expected, actual in zip(["line", "branch", "function"], combined, tables):
        check("sum vs cumulative gcc " + name, expected, dict(actual))
    if args.merged:
        for name, expected, actual in zip(["line", "branch", "function"], combined, extract_info(args.merged)):
            check("published merge vs cumulative gcc " + name, expected, actual)


if __name__ == "__main__":
    main()
