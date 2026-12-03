"""Copy the two complete Fairbanks profiles from the NOAA station ZIP."""
import hashlib
import itertools
import sys
import zipfile
from pathlib import Path

PREFIX = b"#USM00070261 2000 01 01 "
HOURS = {b"00", b"12"}
MEMBER = "USM00070261-data.txt"


def extract(archive):
    chunks = []
    seen = set()
    with zipfile.ZipFile(archive) as zipped, zipped.open(MEMBER) as stream:
        numbered = enumerate(stream, 1)
        for number, line in numbered:
            if line.startswith(PREFIX) and line[24:26] in HOURS:
                records = list(itertools.islice(numbered, int(line[32:36])))
                assert records and all(not row.startswith(b"#") for _, row in records)
                chunks.append(line + b"".join(row for _, row in records))
                print(f"{line[24:26].decode()} UTC: archive lines {number}–{records[-1][0]}")
                seen.add(line[24:26])
            if seen == HOURS:
                break
    if seen != HOURS:
        raise ValueError("Two expected soundings were not found")
    return b"".join(chunks)


if __name__ == "__main__":
    result = extract(sys.argv[1])
    Path(sys.argv[2]).write_bytes(result)
    print(hashlib.sha256(result).hexdigest())
