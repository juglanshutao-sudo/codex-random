"""Feasibility probe for a well-formed PCM BWF. Not the validation path."""
import hashlib
import json
from pathlib import Path
import struct
import sys

path = Path(sys.argv[1])
with path.open("rb") as source:
    assert source.read(4) == b"RIFF"
    source.seek(8)
    assert source.read(4) == b"WAVE"
    report = {"source": path.name}
    while header := source.read(8):
        tag, size = struct.unpack("<4sI", header)
        start = source.tell()
        if tag == b"bext":
            prefix = source.read(320)
            report["originator"] = prefix[256:288].strip(b"\0").decode("ascii")
            report["reference"] = prefix[288:320].strip(b"\0").decode("ascii")
        if tag == b"data":
            digest = hashlib.sha256()
            left = size
            while left:
                part = source.read(min(65536, left))
                assert part
                digest.update(part)
                left -= len(part)
            report.update(bytes=size, sha256=digest.hexdigest())
        source.seek(start + size + size % 2)
    print(json.dumps(report, indent=2))
