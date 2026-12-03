"""Validate the reversible quoting hypothesis before building the archive CLI."""
import hashlib
import io
import re


def main():
    lines = [b"From zero\r\n", b">From one\n", b">>From two\r\n",
             b">>From\n", b" From literal\n", b"\xff\x00\n", b">>>From end"]
    expected = [b">From zero\r\n", b">>From one\n", b">>>From two\r\n",
                b">>From\n", b" From literal\n", b"\xff\x00\n", b">>>>From end"]
    raw = b"".join(expected)
    decoded = [line[1:] if re.match(rb"^>+From ", line) else line for line in io.BytesIO(raw)]
    assert decoded == lines
    rebuilt = b"".join(b">" + line if re.match(rb"^>*From ", line) else line for line in decoded)
    assert rebuilt == raw
    print(f"{len(lines)} physical lines, CRLF + LF, 4 quoted, no final LF; {len(raw)} bytes")
    print(f"original = rebuilt SHA-256 {hashlib.sha256(rebuilt).hexdigest()}")


if __name__ == "__main__":
    main()
