import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from layout import parse, render

doc = parse(json.loads((root / "examples/closing-suffix.json").read_text()))
results = [render(doc, w) for w in (6, 7)]
assert [r["text"].encode() for r in results] == [b"(aa\nbb)", b"(aa bb)"]
assert results[0]["groups"][0]["witness"] == {
    "fits": False, "reason": "overflow", "source": "close", "scope": "suffix",
    "column": 7, "token_offset": 0, "token_start": 7,
}
print(json.dumps(results, indent=2))
