"""A bounded two-state Conway RLE reader. Coordinates are relative to the header."""
from dataclasses import dataclass
from pathlib import Path
import re

FILE_BYTES = 1_048_576
DIMENSION = 1_000_000_000
HEADER = re.compile(r"x\s*=\s*([0-9]+)\s*,\s*y\s*=\s*([0-9]+)(?:\s*,\s*rule\s*=\s*(\S+))?", re.ASCII)
TOKEN = re.compile(r"([1-9][0-9]*)?([bo$!])|[ \t]+", re.ASCII)


def bounded_read(path, maximum):
    with Path(path).open("rb") as source:
        data = source.read(maximum + 1)
    if len(data) > maximum:
        raise ValueError(f"file exceeds {maximum} bytes")
    return data


def number(s):
    s = s.lstrip("0") or "0"
    if len(s) > 10 or int(s) > DIMENSION:
        raise ValueError(f"dimension or run exceeds {DIMENSION}")
    return int(s)


@dataclass
class Seed:
    population: int
    cells: set | None


def decode(data, live_limit):
    if len(data) > FILE_BYTES:
        raise ValueError(f"input exceeds {FILE_BYTES} bytes")
    width = height = None
    ended = False
    x = y = population = 0
    cells = set()
    for line_no, raw in enumerate(data.decode("utf-8").split("\n"), start=1):
        indent = len(raw) - len(raw.lstrip(" \t"))
        line = raw[indent:].rstrip(" \r\t")
        if not line:
            continue
        if line.startswith("#"):
            if line.startswith(("#CXRLE", "#P", "#R", "#r")):
                raise ValueError(f"line {line_no}: extended position/rule metadata unsupported")
            continue
        if width is None:
            match = HEADER.fullmatch(line)
            if not match:
                raise ValueError(f"line {line_no}: expected x, y and optional B3/S23 rule")
            width, height = (number(s) for s in match.group(1, 2))
            rule = match.group(3)
            if rule and rule.upper() not in ("B3/S23", "23/3"):
                raise ValueError(f"line {line_no}: expected the Conway rule B3/S23 or 23/3")
            continue
        index = 0
        while index < len(line):
            token = TOKEN.match(line, index)
            location = f"line {line_no}, column {indent + index + 1}"
            if not token:
                raise ValueError(f"{location}: invalid run")
            index = token.end()
            count, symbol = token.group(1, 2)
            if symbol is None:
                continue
            if ended:
                raise ValueError(f"{location}: data after !")
            n = number(count) if count else 1
            if symbol == "!":
                if count:
                    raise ValueError(f"{location}: end marker takes no count")
                ended = True
            elif symbol == "$":
                y += n
                x = 0
                if y > height:
                    raise ValueError(f"{location}: row exceeds declared height")
            else:
                if y >= height or x + n > width:
                    raise ValueError(f"{location}: run exceeds declared dimensions")
                if symbol == "o":
                    population += n
                    if population > live_limit:
                        cells = None
                    elif cells is not None:
                        cells.update((xx, y) for xx in range(x, x + n))
                x += n
    if width is None or not ended:
        raise ValueError("missing header or terminating !")
    return Seed(population, cells)
