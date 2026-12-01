"""Emit a deterministic mixed-frame PAM stream on stdout."""
import struct
import sys

frames = (
    b"P7\n# raster begins with the magic bytes\nWIDTH 2\nHEIGHT 1\n"
    b"DEPTH 3\nMAXVAL 255\nTUPLTYPE RGB\nENDHDR\n" + b"P7\n\x00\xff\x23",
    b"P7\n# 12-bit greyscale and opacity, stored as big-endian words\nHEIGHT 1\n"
    b"WIDTH 3\nDEPTH 2\nMAXVAL 4095\nTUPLTYPE GRAYSCALE_ALPHA\nENDHDR\n"
    + struct.pack(">6H", 1, 4095, 256, 1024, 4095, 0),
    b"P7\nWIDTH 1\nHEIGHT 2\nDEPTH 1\nMAXVAL 1\nTUPLTYPE BLACKANDWHITE\nENDHDR\n\x00\x01",
)

if __name__ == "__main__":
    for frame in frames:
        sys.stdout.buffer.write(frame)
