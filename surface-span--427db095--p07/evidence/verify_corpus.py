"""Black-box verification of every French GSD r2.15 test token, against source rows."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys


path = Path(sys.argv[1])
raw = path.read_bytes()
digest = sha256(raw).hexdigest()
if digest != "f786c60a89fc7a711488a519c91e7d6ca5c9423178ba7edbf3c47198850119de":
    raise SystemExit("input differs from pinned French GSD r2.15 test file")
lines = raw.decode().splitlines()
blocks = raw.decode().rstrip("\n").split("\n\n")
cli = Path(__file__).resolve().parents[1] / "surface_span.py"
output = subprocess.check_output([sys.executable, str(cli), str(path), "--format", "jsonl"], encoding="utf-8").splitlines()
assert len(output) == len(blocks)
counts = Counter()
for block, line in zip(blocks, output):
    r = json.loads(line)
    ref = next(l[len("# text = "):] for l in block.splitlines() if l.startswith("# text = "))
    assert r["status"] == "match" and ref == r["text"] == r["reference"]
    columns = [l.split("\t") for l in block.splitlines() if not l.startswith("#")]
    integers = [c for c in columns if c[0].isdecimal()]
    counts["integer_plus_spaces_exact"] += " ".join(c[1] for c in integers) == ref
    integer_spaced = "".join(c[1] + (" " if i+1<len(integers) and "SpaceAfter=No" not in c[9].split("|") else "") for i,c in enumerate(integers))
    counts["integer_plus_spaceafter_exact"] += integer_spaced == ref
    counts["surface_exact_sentences"] += 1
    counts["sentence_has_range"] += any("-" in c[0] for c in columns)
    for token in r["tokens"]:
        key, form = lines[token["line"] - 1].split("\t")[:2]
        assert (key, form) == (token["id"],token["form"])
        assert ref[slice(*token["char"])] == ref.encode()[slice(*token["byte"])].decode() == form
        for m in token["members"]:
            assert lines[m["line"] - 1].split("\t")[:2] == [m["id"],m["form"]]
        counts["verified_tokens"] += 1
        counts["verified_multiword_tokens"] += bool(token["members"])
print(json.dumps(dict(input_sha256=digest, sentences=len(blocks), **counts), indent=2))
