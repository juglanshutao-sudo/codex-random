"""Verify the recorded NOAA snapshot and re-extract its five complete source lines."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def extract(original, manifest):
    raw = original.read_bytes()
    if hashlib.sha256(raw).hexdigest() != manifest["source_sha256"]:
        raise ValueError("source version differs from the recorded snapshot")
    lines = raw.splitlines(keepends=True)
    output = bytearray()
    for entry in manifest["records"]:
        line = lines[entry["station_file_line"]-1]
        if line[:21].decode("ascii") != entry["key"]:
            raise ValueError("station line does not match the registered element and month")
        output.extend(line)
    if hashlib.sha256(output).hexdigest() != manifest["sample_sha256"]:
        raise ValueError("selected lines differ from the archived sample")
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    args = parser.parse_args()
    try:
        sys.stdout.buffer.write(extract(args.original, json.loads((HERE/"examples/source.json").read_text())))
    except (OSError, ValueError) as error:
        parser.exit(2, f"{error}\n")
