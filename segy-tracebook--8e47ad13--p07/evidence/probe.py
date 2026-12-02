"""Independent, dataset-specific byte probe for the first three SOS4 migrated traces."""
from pathlib import Path
import hashlib
import struct

p = Path(__file__).resolve().parents[1] / "examples/sos4-prefix.sgy"
data = p.read_bytes()
print("sha256", hashlib.sha256(data).hexdigest())
print("revision bytes", data[3500:3502].hex())
print("input bytes", len(data))
# For this survey the binary header specifies 4501 IBM 4-byte sample words.
size = 240 + 4501 * 4
for i in range(3):
    header = 3600 + i * size
    ns, dt = struct.unpack_from(">HH", data, header + 114)
    seq, = struct.unpack_from(">i", data, header)
    print("trace", i + 1, "seq", seq, "header", header, "end", header + size,
          "samples", ns, "interval", dt, "sample100(hex)", data[header + 636:header + 640].hex())
    assert (ns, dt) == (4501, 4000)
assert header + size == len(data)
