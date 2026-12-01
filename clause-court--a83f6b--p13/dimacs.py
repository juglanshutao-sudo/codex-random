"""Shared DIMACS input profile. Clause IDs are one-based source occurrences."""
from dataclasses import dataclass
import hashlib
from pathlib import Path
import re

MAX_VARS = 14
MAX_CLAUSES = 128
MAX_LITERALS = 2048
MAX_BYTES = 256 * 1024
NATURAL = re.compile(r"[0-9]+")
INTEGER = re.compile(r"-?[0-9]+")


@dataclass(frozen=True)
class Formula:
    variables: int
    clauses: tuple
    digest: str


def read_bytes(path):
    with Path(path).open("rb") as source:
        data = source.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError(f"{path}: file exceeds {MAX_BYTES} bytes")
    return data


def parse(data):
    header = None
    clauses, current = [], []
    total = 0
    for lineno, raw in enumerate(data.decode("utf-8").splitlines(), 1):
        words = raw.split()
        if not words or words[0] == "c":
            continue
        if words[0] == "p":
            if header is not None or len(words) != 4 or words[1] != "cnf":
                raise ValueError(f"line {lineno}: expected one 'p cnf V C' header")
            if not all(NATURAL.fullmatch(token) for token in words[2:]):
                raise ValueError(f"line {lineno}: invalid header counts")
            header = tuple(map(int, words[2:]))
            if header[0] > MAX_VARS or header[1] > MAX_CLAUSES:
                raise ValueError(f"profile limit: {MAX_VARS} variables, {MAX_CLAUSES} clauses")
            continue
        if header is None:
            raise ValueError(f"line {lineno}: missing p cnf header")
        for token in words:
            if not INTEGER.fullmatch(token):
                raise ValueError(f"line {lineno}: expected a signed integer, found {token!r}")
            value = int(token)
            if value == 0:
                if token != "0":
                    raise ValueError(f"line {lineno}: use plain 0 to terminate a clause")
                clauses.append(tuple(current))
                current = []
                if len(clauses) > header[1]:
                    raise ValueError(f"line {lineno}: more clauses than declared")
            else:
                if abs(value) > header[0]:
                    raise ValueError(f"line {lineno}: literal {value} exceeds declared range")
                total += 1
                if total > MAX_LITERALS:
                    raise ValueError(f"profile limit: {MAX_LITERALS} literal occurrences")
                current.append(value)
    if header is None:
        raise ValueError("missing p cnf header")
    if current:
        raise ValueError("unterminated last clause (expected 0)")
    if len(clauses) != header[1]:
        raise ValueError(f"declared {header[1]} clauses but found {len(clauses)}")
    return Formula(header[0], tuple(clauses), hashlib.sha256(data).hexdigest())
