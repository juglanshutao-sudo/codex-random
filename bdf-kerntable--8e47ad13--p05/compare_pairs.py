"""Compare effective pair actions in two classic TFM files with the same slot encoding."""
import argparse
import csv
from pathlib import Path
import sys

from tfmpairs import Font


def rules(font):
    return {(row["left"], row["right"]): row for row in font.pairs()}


def action(rule):
    if rule is None:
        return ""
    if rule["operation"] == "KRN":
        return f"KRN {rule['kern_raw']}/1048576"
    return f"{rule['operation']} {rule['replacement']}"


def differences(old, new):
    before, after = rules(old), rules(new)
    for left, right in sorted(before.keys() | after.keys(), key=lambda pair: tuple(256 if x == "boundary" else x for x in pair)):
        first, second = before.get((left, right)), after.get((left, right))
        if action(first) != action(second):
            yield (left, right, action(first), action(second),
                   first["offset"] if first else "", second["offset"] if second else "")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    try:
        fonts = []
        for path in (args.before, args.after):
            with path.open("rb") as source:
                fonts.append(Font(source.read(32767 * 4 + 1)))
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(("left", "right", "before", "after", "before_instruction_byte", "after_instruction_byte"))
        writer.writerows(differences(*fonts))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"TFM comparison failed: {exc}\n")


if __name__ == "__main__":
    main()
