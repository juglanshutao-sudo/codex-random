"""Initial probe: what breaks if one splits ADI lines or greedily picks a neighbour?"""
import re
from pathlib import Path

spec = Path(__file__).resolve().parents[1] / "samples/spec-wn4azy.adi"
text = spec.read_bytes().decode("ascii").replace("<eor>", "<APP_PROBE_MEMO:7:S>x<EOR>y<eor>")
i = 0
fields = {}
while text[i:i+5].lower() != "<eor>":
    tag = re.match(r"<([^:>]+):(\d+)(?::[A-Z])?>", text[i:], re.I)
    i += tag.end()
    length = int(tag[2])
    fields[tag[1].upper()] = text[i:i+length]
    i += length
assert fields["CALL"] == "WN4AZY" and fields["APP_PROBE_MEMO"] == "x<EOR>y"
print("Literal EOR markers:", text.lower().count("<eor>"), "decoded QSO: 1; payload:", fields["APP_PROBE_MEMO"])
left, right = [0, 20], [9, 11]
edges = [(a,b) for a in left for b in right if abs(a-b) <= 15]
print("Candidate time pairs (s):", edges)
print("Possible one-to-one complete assignments:", sum((0,b) in edges and (20,20-b) in edges for b in right))
assert len(edges) == 4
