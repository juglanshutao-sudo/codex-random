"""Integer Volume file format, shared by the otherwise separate producer and checker."""
import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path

MAX_DIMENSION = 128
MAX_ENTRY_BITS = 1024
MAX_BYTES = 8 * 1024 * 1024
# A 128-by-128 determinant at 1024 bits per entry needs < 40,000 decimal digits.
# Leave room for the final prime and for intermediate serialized values.
DECIMAL = re.compile(r"0|-?[1-9][0-9]*\Z")
if hasattr(sys, "set_int_max_str_digits"):
    sys.set_int_max_str_digits(42_000)


def require(test, message):
    if not test:
        raise ValueError(message)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def read_json(path):
    with Path(path).open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    require(len(data) <= MAX_BYTES, "document exceeds 8 MiB")
    try:
        return json.loads(data.decode("utf-8"), object_pairs_hook=unique_object)
    except RecursionError as exc:
        raise ValueError("excessive JSON nesting") from exc


def matrix_from(path):
    rows = read_json(path)
    require(type(rows) is list and len(rows) <= MAX_DIMENSION,
            "expected an array of at most 128 rows")
    for i, row in enumerate(rows):
        require(type(row) is list and len(row) == len(rows), f"row {i+1} is not square")
        for j, value in enumerate(row):
            if type(value) is str and len(value) <= 310 and DECIMAL.fullmatch(value):
                value = int(value)
            require(type(value) is int and value.bit_length() <= MAX_ENTRY_BITS,
                    f"entry ({i+1},{j+1}) must be an integer of at most 1024 magnitude bits")
            row[j] = value
    return rows


def digest(rows):
    compact = json.dumps(rows, separators=(",", ":")).encode("ascii")
    return hashlib.sha256(compact).hexdigest()


def write_json(path, result):
    data = json.dumps(result, indent=2) + "\n"
    if path is None:
        sys.stdout.write(data)
        return
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=Path(path).parent,
                                     prefix=".integer-volume-", delete=False) as stream:
        temporary = stream.name
        try:
            stream.write(data)
            stream.close()
            os.replace(temporary, path)
        finally:
            Path(temporary).unlink(missing_ok=True)
