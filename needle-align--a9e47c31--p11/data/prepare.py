"""Rebuild the distributed excerpts from the pinned eBible.org VPL archives."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
SHA = {
    "engwebp": "8970a1482027f9417305ed3a4ff5166548fb36ad2dcdad29c041de294c3ac506",
    "fraLSG": "fcdeac5aa1ebf857835a41bfa11f8fe5685c31ea602418a2998d4c870488f54b",
}
BOOKS = {"train": ["GEN", "EXO", "RUT", "JON", "JOS"],
         "dev": ["1SA"], "test": ["EST", "DAN", "JDG"]}


def read(path, lang):
    if sha256(path.read_bytes()).hexdigest() != SHA[lang]:
        raise ValueError(f"archive version differs: {lang}")
    with ZipFile(path) as z:
        lines = z.read(f"{lang}_vpl.txt").decode("utf-8-sig").splitlines()
    entries = {}
    for line in lines:
        match = re.fullmatch(r"(\w+) (\d+):(\d+) (.+)", line)
        if match:
            book, chapter, verse, verse_text = match.groups()
            entries[book, int(chapter), int(verse)] = verse_text.strip()
    return entries


def split_first(text):
    # Preserve punctuation in both streams, combine subsequent sentences.
    return re.split(r"(?<=[.!?])\s+|(?<=[.!?]”)\s+", text, maxsplit=1)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for lang in SHA:
        p.add_argument(lang, type=Path)
    args = p.parse_args()
    source, target = (read(getattr(args, k), k) for k in SHA)
    for split, books in BOOKS.items():
        docs = []
        for book in books:
            links = []
            for verse in range(1, 17):
                key = book, 1, verse
                s, t = source[key], target[key]
                ss, tt = split_first(s), split_first(t)
                # Keep jointly segmented verses intact. The source supplies
                # verse correspondence but no sub-verse lexical alignments.
                if len(ss) == len(tt) == 2:
                    ss, tt = [s], [t]
                links.append({"ref": f"{book} 1:{verse}", "s": ss, "t": tt})
            docs.append({"id": f"{book}-1", "links": links})
        (ROOT / f"{split}.json").write_text(json.dumps(docs, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")


if __name__ == "__main__":
    main()
