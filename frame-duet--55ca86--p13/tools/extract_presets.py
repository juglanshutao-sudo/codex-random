"""Copy a real RIFF sfbk/pdta/phdr record prefix from the provided TimGM6mb file."""
from pathlib import Path
import hashlib
import json
import struct
import sys

def chunks(raw, start, end):
    i = start
    while i < end:
        if i + 8 > end:
            raise ValueError("truncated RIFF header")
        tag, size = struct.unpack_from("<4sI", raw, i)
        first = i + 8
        last = first + size
        if last + (size % 2) > end:
            raise ValueError("RIFF chunk exceeds parent")
        yield tag, first, last
        i = last + size % 2

if __name__ == "__main__":
    src, dest = map(Path, sys.argv[1:3])
    raw = src.read_bytes()
    if raw[:4] != b"RIFF" or raw[8:12] != b"sfbk" or struct.unpack_from("<I",raw,4)[0] != len(raw)-8:
        raise ValueError("expected a complete SoundFont RIFF")
    _, pdta, end = next(c for c in chunks(raw,12,len(raw)) if c[0]==b"LIST" and raw[c[1]:c[1]+4]==b"pdta")
    _, start, last = next(c for c in chunks(raw,pdta+4,end) if c[0] == b"phdr")
    assert (last-start) % 38 == 0 and last-start >= 8*38
    excerpt = raw[start:start+8*38]
    dest.write_bytes(excerpt)
    print(json.dumps(dict(source=src.name, source_sha256=hashlib.sha256(raw).hexdigest(),
                          chunk="RIFF:sfbk/LIST:pdta/phdr", start=start, end=start+len(excerpt),
                          records=8, record_bytes=38, sha256=hashlib.sha256(excerpt).hexdigest()), indent=2))
