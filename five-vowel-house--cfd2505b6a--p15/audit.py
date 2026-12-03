"""Audit five UTF-8 manuscripts. Uses only the Python standard library."""
import argparse
import csv
import os
import re
import tempfile
import sys
from pathlib import Path

VOICES = "aeiou"
PUNCTUATION = set(' ,.?!"')
WORD = re.compile("[A-Za-z]+(?:'[A-Za-z]+)*")


def inspect(text, voice):
    rows, issues = [], []
    for n, line in enumerate(text.split("\n"), 1):
        covered = set()
        for ordinal, match in enumerate(WORD.finditer(line), 1):
            word = match.group()
            start = match.start()
            covered.update(range(start, match.end()))
            vowels = "".join(c for c in word.lower() if c in VOICES + "y")
            rows.append((voice.upper(), n, ordinal, start + 1, match.end(), word, vowels))
            if voice not in vowels:
                issues.append((n, start + 1, f"{word!r} has no {voice.upper()}"))
            for offset, c in enumerate(word.lower()):
                if c in VOICES + "y" and c != voice:
                    issues.append((n, start + offset + 1, f"{word!r} contains {c.upper()}"))
        for col, char in enumerate(line):
            if col not in covered and char not in PUNCTUATION:
                issues.append((n, col + 1, f"forbidden character {char!r}"))
    if not rows:
        issues.append((1, 1, "empty manuscript"))
    return rows, issues


def write_report(report, source, rows):
    destination = report.resolve()
    if destination.exists():
        project = Path(__file__).resolve().parent
        for directory in {source, project/"poems", project/"coda"}:
            for voice in VOICES:
                manuscript = directory / f"{voice}.txt"
                if manuscript.exists() and destination.samefile(manuscript):
                    raise OSError("report path refers to a manuscript")
        if not destination.is_file():
            raise OSError("report destination must be a regular file")
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", dir=destination.parent, prefix=".vowel-",
                                         encoding="utf-8", newline="", delete=False) as out:
            temporary = Path(out.name)
            tsv = csv.writer(out, delimiter="\t", lineterminator="\n")
            tsv.writerow(("voice", "line", "word", "start_col", "end_col", "text", "vowels_in_order"))
            tsv.writerows(rows)
            out.flush()
            os.fsync(out.fileno())
        os.replace(temporary, destination)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path("poems"))
    parser.add_argument("--report", type=Path, help="save per-word TSV (clean corpus only)")
    args = parser.parse_args()
    result, bad = [], False
    for voice in VOICES:
        path = args.source / f"{voice}.txt"
        try:
            source = path.read_bytes().decode("utf-8").replace("\r\n", "\n")
        except (OSError, UnicodeError) as exc:
            print(f"{path}: {exc}", file=sys.stderr)
            bad = True
            continue
        rows, issues = inspect(source, voice)
        result.extend(rows)
        for n, col, reason in issues:
            print(f"{path}:{n}:{col} {reason}", file=sys.stderr)
        bad |= bool(issues)
        count = sum(row[6].count(voice) for row in rows)
        print(f"{voice.upper()}  words={len(rows)}  target_letters={count}  issues={len(issues)}")
    if bad:
        return 1
    if args.report:
        try:
            write_report(args.report, args.source, result)
        except (OSError, RuntimeError) as exc:
            print(f"Cannot write {args.report}: {exc}", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
