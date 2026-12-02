"""Independent byte-level frame-boundary probe used before the main parser."""
import struct

h1 = b"P7\nWIDTH 3\nHEIGHT 1\nDEPTH 1\nMAXVAL 255\nENDHDR\n"
h2 = b"P7\nWIDTH 2\nHEIGHT 1\nDEPTH 2\nMAXVAL 65535\nENDHDR\n"
packed = h1 + b"P7\n" + h2 + bytes.fromhex("1234 0001 0100 ff00")
off2 = len(h1) + 3 * 1 * 1
data2 = off2 + len(h2)
assert packed[off2:off2+3] == b"P7\n"
samples = struct.unpack_from(">4H", packed, data2)
assert samples == (4660, 1, 256, 65280)
print("magic occurrences", [i for i in range(len(packed)) if packed.startswith(b"P7\n", i)])
print("actual frame starts", [0, off2])
print("big-endian plane ranges", [(min(samples[i::2]), max(samples[i::2])) for i in range(2)])
