"""V0 probe: test published multipart numbering and checksum assumptions on raw bytes."""
from collections import defaultdict
from functools import reduce
from operator import xor
from pathlib import Path

sample = Path(__file__).resolve().parents[1] / "examples/trimble-alloy.nmea"
groups = defaultdict(list)
observed = 0
for line, sentence in enumerate(sample.read_bytes().splitlines(), 1):
    body, claim = sentence[1:].split(b"*")
    actual = f"{reduce(xor, body):02X}".encode()
    talker, total, part, visible, *rest = body.split(b",")
    valid = claim == actual
    if valid:
        groups[talker[:2].decode()].append(int(part))
        observed += len(rest) // 4
    print(f"{line} {talker.decode()} {part.decode()}/{total.decode()} "
          f"wire={claim.decode()} computed={actual.decode()} accepted={valid}")
print(f"accepted_groups={dict(groups)} accepted_satellite_observations={observed}")
assert groups == {"GP": [1, 2, 3, 4], "GL": [5, 6, 7]}
assert observed == 22
