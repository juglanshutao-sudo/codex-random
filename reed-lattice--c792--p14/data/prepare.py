"""Rebuild the included normalized corpus from NLTK's Gutenberg archive."""
import argparse
import hashlib
import re
from pathlib import Path
from zipfile import ZipFile

SOURCE_SHA = "5ce9042c0d8536b072b61d4c7c4e6d70c72d9dbb5f3d816261326d9280749266"
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("zip_path", type=Path)
args = parser.parse_args()
with ZipFile(args.zip_path) as archive:
    raw = archive.read("gutenberg/carroll-alice.txt")
if hashlib.sha256(raw).hexdigest() != SOURCE_SHA:
    raise SystemExit("Unexpected edition of the source text")
chapter = 0
rows = {"train": [], "heldout": []}
for line in raw.decode("ascii").splitlines():
    if re.match(r"^\s*CHAPTER [IVX]+(?:\.|$)", line):
        chapter += 1
        continue
    if not chapter or (chapter == 12 and line.strip() == "Alice's Evidence"):
        continue
    words = re.findall(r"[a-z]+(?:'[a-z]+)*", line.lower())
    if words:
        rows["train" if chapter <= 10 else "heldout"].append(" ".join(words))
assert chapter == 12, chapter
for label, lines in rows.items():
    path = Path(__file__).parent / (label + ".txt")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(label, len(lines), "lines", sum(len(row.split()) for row in lines), "tokens")
