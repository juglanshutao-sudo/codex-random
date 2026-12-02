"""Rebuild the licensed excerpt from UD English GUM r2.16 original CoNLL-U."""
import argparse
import json
from pathlib import Path

GENRES = {"news", "speech", "court"}


def import_split(source, destination):
    docs = []
    active = None
    for line in source.read_text(encoding="utf-8").splitlines():
        if line.startswith("# newdoc id = "):
            doc_id = line.split(" = ", 1)[1]
            active = None
            if doc_id.split("_")[1] in GENRES:
                active = {"id": doc_id, "sentences": []}
                docs.append(active)
        if active is None:
            continue
        for field, prefix in [("author", "# meta::author = "), ("url", "# meta::sourceURL = ")]:
            if line.startswith(prefix):
                active[field] = line[len(prefix):]
        if line.startswith("# text = "):
            active["sentences"].append(line[len("# text = "):])
    records = []
    for doc in docs:
        sentences = doc.pop("sentences")
        end, ends = -1, []
        for sentence in sentences:
            end += len(sentence) + 1
            ends.append(end)
        records.append({**doc, "text": " ".join(sentences), "ends": ends})
    destination.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records), encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("upstream", type=Path)
    ap.add_argument("output", type=Path)
    args = ap.parse_args()
    import_split(args.upstream, args.output)
