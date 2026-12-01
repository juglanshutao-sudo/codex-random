"""Build the edition's JSONL fixtures from the pinned, unmodified source."""
import argparse
import hashlib
import json
from pathlib import Path
import re

SHA256 = "64dd04d805964a7c8f946072fcc8ba11d01613c8e6faf908511a28930dcb28e1"
SOURCE = "https://raw.githubusercontent.com/GITenberg/The-Federalist-Papers_1404/7effe9c7518aa38e80f23664419a3e28b7993127/1404.txt"


def extract(source, directory):
    raw = source.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHA256:
        raise ValueError("Source bytes do not match the pinned edition")
    lines = raw.decode("ascii").splitlines()
    sections = [(i, int(m[1])) for i, line in enumerate(lines)
                if (m := re.fullmatch(r"FEDERALIST No\. (\d+)\.? *", line))]
    if [n for _, n in sections] != list(range(1, 86)):
        raise ValueError("Expected all 85 essays")
    rows, fresh = [], []
    for pos, (first, essay) in enumerate(sections):
        last = sections[pos + 1][0] if pos + 1 < len(sections) else len(lines)
        start = next(i for i in range(first, last)
                     if re.match(r"To the People of the State of New York[:.]", lines[i], re.I)) + 1
        stop = next((i for i in range(start, last) if lines[i].startswith("PUBLIUS")), last)
        body = "\n".join(lines[start:stop])
        count = 0
        for index, m in enumerate(re.finditer(r"(?m)^\S[^\n]*(?:\n(?=\S)[^\n]*)*", body), 1):
            paragraph = " ".join(m[0].split())
            if len(paragraph.split()) < 30:
                continue
            count += 1
            line = start + body.count("\n", 0, m.start()) + 1
            group = f"F{essay:02}"
            record = dict(id=f"{group}-p{index:02}", group=group, line=line, text=paragraph)
            if essay == 83:
                fresh.append(record)
            else:
                record["split"] = "holdout" if essay % 5 == 0 else "train"
                rows.append(record)
            if count == 10:
                break
    directory.mkdir(parents=True, exist_ok=True)
    for name, records in [("federalist", rows), ("unseen", fresh)]:
        (directory / f"{name}.jsonl").write_text(
            "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records), encoding="utf-8")
        print(name, len(records), "paragraphs,", len({r["group"] for r in records}), "essays")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    extract(args.source, args.destination)
