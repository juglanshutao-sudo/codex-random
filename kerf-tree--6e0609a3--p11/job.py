"""Strict order format and physical sheet identities shared by CLI and replay."""
import hashlib
import json
import unicodedata
from dataclasses import dataclass

MAX_DIM = 1_000_000
MAX_COPIES = 128


def require(ok, message):
    if not ok:
        raise ValueError(message)


def integer(value, field, low, high):
    require(type(value) is int and low <= value <= high,
            f"{field} must be an integer in [{low}, {high}]")
    return value


def fields(obj, keys, where):
    require(type(obj) is dict and obj.keys() == set(keys), f"invalid fields in {where}")


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate JSON key: {key}")
        result[key] = value
    return result


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f, object_pairs_hook=unique_keys)


def digest(obj):
    encoded = json.dumps(obj, sort_keys=True, ensure_ascii=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("ascii")).hexdigest()


@dataclass(frozen=True)
class Part:
    id: str
    w: int
    h: int
    qty: int
    rotate: bool

    def orientations(self):
        yield self.w, self.h, False
        if self.rotate and self.w != self.h:
            yield self.h, self.w, True


@dataclass(frozen=True)
class Sheet:
    id: str
    copy: int
    w: int
    h: int


@dataclass(frozen=True)
class Job:
    kerf: int
    sheets: tuple
    parts: tuple
    digest: str


def parse(raw):
    fields(raw, ("kerf", "stock", "parts"), "order")
    k = integer(raw["kerf"], "kerf", 0, MAX_DIM)
    sheets, parts = [], []
    for tab in ("stock", "parts"):
        rows = raw[tab]
        require(type(rows) is list and 1 <= len(rows) <= MAX_COPIES, f"invalid {tab} rows")
        ids = set()
        count = 0
        for row in rows:
            names = ["id", "width", "height", "qty"]
            if tab == "parts":
                names.append("rotate")
            fields(row, names, tab)
            name = row["id"]
            require(type(name) is str and name.strip() == name and 1 <= len(name) <= 64
                    and all(not unicodedata.category(c).startswith("C") for c in name),
                    f"invalid id in {tab}")
            require(name not in ids, f"duplicate {tab} id: {name}")
            ids.add(name)
            w = integer(row["width"], "width", 1, MAX_DIM)
            h = integer(row["height"], "height", 1, MAX_DIM)
            qty = integer(row["qty"], "qty", 1, MAX_COPIES)
            count += qty
            require(count <= MAX_COPIES, f"at most {MAX_COPIES} copies in {tab}")
            if tab == "stock":
                sheets.extend(Sheet(name, i + 1, w, h) for i in range(qty))
            else:
                require(type(row["rotate"]) is bool, "rotate must be true or false")
                parts.append(Part(name, w, h, qty, row["rotate"]))
    return Job(k, tuple(sheets), tuple(parts), digest(raw))
