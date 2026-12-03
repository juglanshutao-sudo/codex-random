"""Verify fragment characters and source rows against four observed BHTB encodings."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys


file = Path(sys.argv[1])
data = file.read_bytes()
digest = sha256(data).hexdigest()
if digest != "eb4619196090133221e492a9ea0f52fe1f02f05ac52c4b12296770d65ee4b6a1":
    raise SystemExit("file differs from pinned Bhojpuri-BHTB r2.15 test set")
cli = Path(__file__).resolve().parents[1] / "surface_span.py"
result = subprocess.check_output([sys.executable, str(cli), str(file), "--annotated", "--format", "jsonl"])
source_lines = data.decode().splitlines()
blocks = data.decode().strip().split("\n\n")
lines = result.decode().splitlines()
assert len(lines) == len(blocks)
# Pin the observed encodings, with literal byte expectations independent of the CLI decoder.
spacings = {r"SpacesAfter=\n": b"\n", r"SpacesAfter=\s\s": b"  ",
            r"SpacesAfter=\s\n": b" \n", r"SpacesAfter=\n\n": b"\n\n"}
counts, attrs = Counter(), Counter()
for block, line in zip(blocks, lines):
    record = json.loads(line)
    assert record["status"] == "match"
    fragment = record["annotated_fragment"]
    raw = fragment["text"].encode()
    spans = iter(fragment["segments"])
    rows = [l.split("\t") for l in block.splitlines() if not l.startswith("#")]
    assert all(row[0].isdecimal() for row in rows)
    pos = 0
    for i, row in enumerate(rows):
        misc = row[-1].split("|")
        ext = [a for a in misc if a.startswith("SpacesAfter=")]
        assert len(ext) <= 1
        if ext:
            attr = ext[0]
            attrs[attr] += 1
            counts["explicit_tail" if i+1 == len(rows) else "explicit_internal"] += 1
            gap, gap_source = spacings[attr], "MISC.SpacesAfter"
        elif "SpaceAfter=No" in misc:
            gap, gap_source = b"", "MISC.SpaceAfter=No"
        elif i+1 == len(rows):
            gap, gap_source = b"", "sentence_end"
        else:
            gap, gap_source = b" ", "default_space"
        for kind, expected, source in (("token", row[1].encode(), "FORM"), ("after", gap, gap_source)):
            span = next(spans)
            assert (span["kind"], span["id"], span["source"]) == (kind, row[0], source)
            assert source_lines[span["line"]-1].split("\t") == row
            assert span["byte"] == [pos, pos + len(expected)]
            assert raw[slice(*span["byte"])] == expected
            assert fragment["text"][slice(*span["char"])].encode() == expected
            pos += len(expected)
            counts["verified_segments"] += 1
        counts["verified_tokens"] += 1
    assert pos == len(raw) and next(spans, None) is None
    counts["basic_matches_reference"] += 1
    counts["fragment_differs_from_basic"] += fragment["text"] != record["text"]
print(json.dumps({"sha256": digest, "sentences": len(lines), **counts, "encodings": dict(sorted(attrs.items()))}, indent=2))
