"""Check the source-mail edge case directly in the transport bytes."""
import hashlib
import sys
from pathlib import Path

raw = Path(sys.argv[1]).read_bytes()
expected = "ab360a7d195c97ed77ae5d2c2c2dbd212bbab257901dd8614e35342df818ac9e"
assert hashlib.sha256(raw).hexdigest() == expected
headers, body = raw.split(b"\r\n\r\n", 1)
assert b"DelSP=yes" in headers
lines = body.removesuffix(b"\r\n").split(b"\r\n")
soft = [n for n, line in enumerate(lines, 1) if line.endswith(b" ")]
assert len(lines) == 11 and soft == [7] and lines[7] == b""
print("Source Bugzilla #1934823 attachment 9441605")
print(f"{len(raw)} bytes; SHA-256 {expected}")
print(f"fixed lines={len(lines)}; flowed lines before reconstruction={len(soft)}")
print(f"source L7 terminal byte=0x{lines[6][-1]:02x}; L8 octets={len(lines[7])}")
print("DelSp=yes: L7 + L8 ->", len(lines[6][:-1] + lines[7]), "content bytes")
print("flowed logical units=10; fixed comparison=11")
