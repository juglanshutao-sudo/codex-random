"""Read exported CSV and independently recount the six origin tags by column."""
from collections import Counter
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for name in ["monitor", "lenses"]:
    folder = ROOT / "demo" / name
    meta = json.loads((folder / "dictionary.json").read_text(encoding="utf-8"))
    with (folder / "data.csv").open(encoding="utf-8", newline="") as handle:
        header, *rows = csv.reader(handle)
    with (folder / "origins.csv").open(encoding="utf-8", newline="") as handle:
        tags_header, *tags = csv.reader(handle)
    assert header == tags_header == [a["name"] for a in meta["attributes"]]
    assert len(rows) == len(tags) == meta["rows"]["total"]
    assert all(len(row) == len(header) for row in rows + tags)
    for i, attr in enumerate(meta["attributes"]):
        counts = Counter(row[i] for row in tags)
        assert counts == Counter(attr["counts"])
        for row, tag in zip(rows, tags):
            if tag[i] == "explicit_missing":
                assert row[i] == meta["missing_csv"]
            elif tag[i].startswith("implicit_"):
                assert row[i] == attr["sparse_default"]
    print(f"{name}: {len(rows)} rows, {len(header)} columns, all counts and implicit cells match")
    print("  first row:", rows[0], tags[0])
    print("  last row: ", rows[-1], tags[-1])
