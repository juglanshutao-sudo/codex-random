"""A falsifiable smoke experiment independent of the packaged holdout."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from model import Router, digest

rows = [(label, text) for label, docs in {
    "boxes": ["shelf cart packing crate", "packing boxes shelf crate"],
    "scans": ["scanner pixel exposure scan", "pixel image scanner exposure"]
}.items() for text in docs]
def fit(swapped):
    return Router([{"id": str(i), "label": ("boxes" if label == "scans" else "scans")
                    if swapped else label, "text": text} for i, (label, text) in enumerate(rows)])
if __name__ == "__main__":
    queries = ["scanner exposure pixel", "tundra otter pebble", "scanner shelf"]
    results = [[fit(s).predict(q)["proposal"] for q in queries] for s in (False, True)]
    assert results == [["scans", None, None], ["boxes", None, None]]
    print(json.dumps({"fixture_digest": digest(rows), "queries": queries, "results": results}))
