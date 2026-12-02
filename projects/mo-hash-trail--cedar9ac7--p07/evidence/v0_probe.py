"""Read the installed French libsecret catalog; do not import the final parser."""
import gettext
import hashlib
import json
import struct
import sys
from pathlib import Path

p = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/usr/share/locale/fr/LC_MESSAGES/libsecret.mo")
data = p.read_bytes()
endian = "<" if data[:4] == bytes.fromhex("de120495") else ">"
version, n, orig, trans, size, slots = struct.unpack_from(endian + "6I", data, 4)
assert version == 0 and size > 2
with p.open("rb") as f:
    reference = gettext.GNUTranslations(f)
words = struct.unpack_from(endian + str(size) + "I", data, slots)
rows = []
for i in range(n):
    length, off = struct.unpack_from(endian + "2I", data, orig + 8*i)
    key = data[off:off+length].split(b"\0", 1)[0]
    h = 0
    for byte in key:
        h = (h << 4) + byte
        h ^= (h & 0xf0000000) >> 24
        h &= 0x0fffffff
    pos = h % size
    path = []
    while pos not in path:
        path.append(pos)
        if words[pos] == i + 1:
            break
        assert words[pos] != 0
        pos = (pos + 1 + h % (size - 2)) % size
    assert words[path[-1]] == i + 1
    length, off = struct.unpack_from(endian + "2I", data, trans + 8*i)
    expected = reference.gettext(key.decode(reference.charset()))
    assert data[off:off+length].decode(reference.charset()) == expected
    rows.append({"index": i, "path": path})
print(json.dumps({"catalog": str(p), "sha256": hashlib.sha256(data).hexdigest(), "entries": n, "slots": size, "checks": rows}, indent=2))
