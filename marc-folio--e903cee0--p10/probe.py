"""V0 feasibility probe: inspect one real MARC record without using the converter."""
import hashlib
import json
from pathlib import Path

SOURCE = Path(__file__).parent / "examples" / "tournier.mrc"


def probe():
    raw = SOURCE.read_bytes()
    length = int(raw[:5])
    base = int(raw[12:17])
    assert length == len(raw) and raw[-1] == 0x1D and raw[base - 1] == 0x1E
    directory = raw[24:base - 1]
    fields = []
    for i in range(0, len(directory), 12):
        tag = directory[i:i+3].decode("ascii")
        size = int(directory[i+3:i+7])
        start = base + int(directory[i+7:i+12])
        value = raw[start:start+size]
        assert value[-1] == 0x1E
        fields.append((tag, start, size, len(value.decode("utf-8"))))
    return dict(sha256=hashlib.sha256(raw).hexdigest(), bytes=length, base=base,
                fields=len(fields), subject_count=sum(f[0] == "650" for f in fields),
                accent_examples=[dict(tag=t, start=s, bytes=b, characters=c)
                                 for t, s, b, c in fields if b != c])


if __name__ == "__main__":
    print(json.dumps(probe(), indent=2))
