"""Unweighted DIMACS CNF. Keep original clauses for the independent witness test."""
import hashlib
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Instance:
    variables: int
    rows: tuple
    sha256: str


def parse(data):
    header = None
    rows = []
    row = []
    for line_no, line in enumerate(data.decode("utf-8-sig").splitlines(), 1):
        words = line.split()
        if not words:
            continue
        if words[0] == "c":
            if words[1:2] in (["p"], ["ind"], ["show"], ["weight"]) or (
                    words[1:2] == ["t"] and words[2:] != ["mc"]):
                raise ValueError(f"line {line_no}: unsupported counting directive")
            continue
        if words[0] == "p":
            if header or len(words) != 4 or words[1] != "cnf" or not all(
                    re.fullmatch(r"[0-9]+", w) for w in words[2:]):
                raise ValueError(f"line {line_no}: expected one p cnf N M header")
            header = tuple(map(int, words[2:]))
            if header[0] > 100_000:
                raise ValueError("variable limit is 100000")
            continue
        if not header:
            raise ValueError(f"line {line_no}: missing p cnf header")
        for word in words:
            if not re.fullmatch(r"-?[0-9]+", word):
                raise ValueError(f"line {line_no}: invalid literal {word!r}")
            lit = int(word)
            if abs(lit) > header[0]:
                raise ValueError(f"line {line_no}: literal {lit} exceeds declared range")
            if lit:
                row.append(lit)
            else:
                rows.append(tuple(row))
                row.clear()
    if not header or row or len(rows) != header[1]:
        raise ValueError("missing header, unterminated clause or clause count mismatch")
    return Instance(header[0], tuple(rows), hashlib.sha256(data).hexdigest())
