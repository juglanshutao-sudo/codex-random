"""Second implementation: walk each character and independently tally words."""
from pathlib import Path
import argparse
import string
import sys


def scan(text, target):
    """Use only explicit ASCII character classes and positions."""
    counts = {"words": 0, "target": 0}
    errors = []
    for line_no, line in enumerate(text.replace("\r\n", "\n").split("\n"), 1):
        start = None
        has_target = False
        for i, char in enumerate(line + " "):
            if char in string.ascii_letters:
                if start is None:
                    start = i
                folded = char.lower()
                if folded == target:
                    counts["target"] += 1
                    has_target = True
                elif folded in "aeiouy":
                    errors.append((line_no, i + 1, char))
                continue
            if char == "'" and start is not None and i + 1 < len(line) and line[i+1] in string.ascii_letters:
                continue
            if start is not None:
                counts["words"] += 1
                if not has_target:
                    errors.append((line_no, start + 1, "word lacks target"))
                start, has_target = None, False
            if char not in ' ,.?!"':
                errors.append((line_no, i+1, char))
    if not counts["words"]:
        errors.append((1, 1, "empty manuscript"))
    return counts, errors


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, default=Path("poems"))
    args = p.parse_args()
    failed = False
    for target in "aeiou":
        path = args.source / (target + ".txt")
        try:
            text = path.read_bytes().decode("utf-8")
        except (OSError, UnicodeError) as exc:
            print(exc, file=sys.stderr)
            failed = True
            continue
        counts, errors = scan(text, target)
        print(target, counts, "issues", len(errors))
        for n, c, reason in errors:
            print(f"{path}:{n}:{c} {reason}", file=sys.stderr)
        failed |= bool(errors)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
