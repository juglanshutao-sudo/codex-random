"""Static index parsing and finite one-based set algebra for bead simulations."""
from __future__ import annotations

import hashlib
import json
import math
import re
from bisect import bisect_right
from dataclasses import dataclass, field
from itertools import groupby
from pathlib import Path

MAX_N = 2_147_483_647  # Signed 32-bit IDs accepted by this interchange profile.


class Invalid(ValueError):
    """Human-readable syntax or data error."""


@dataclass(frozen=True)
class Runs:
    """Alternating inclusive starts and exclusive stops of sorted disjoint runs."""

    bounds: tuple[int, ...]

    @classmethod
    def from_ids(cls, ids):
        edges = []
        for i in sorted(ids):
            if edges and edges[-1] == i:
                edges[-1] = i + 1
            else:
                edges.extend((i, i + 1))
        return cls(tuple(edges))

    def pairs(self):
        it = iter(self.bounds)
        return zip(it, it)

    def __len__(self):
        return sum(stop - start for start, stop in self.pairs())

    def has(self, bead):
        return bool(bisect_right(self.bounds, bead) % 2)

    def ids(self):
        for start, stop in self.pairs():
            yield from range(start, stop)

    def combine(self, other, op):
        """Linear sweep; apply coincident left/right changes before emitting."""
        left, right = self.bounds, other.bounds
        a = b = 0
        inside = False
        edges = []
        while a < len(left) or b < len(right):
            if b == len(right) or (a < len(left) and left[a] <= right[b]):
                x = left[a]
            else:
                x = right[b]
            a += a < len(left) and left[a] == x
            b += b < len(right) and right[b] == x
            la, rb = bool(a % 2), bool(b % 2)
            keep = {"|": la or rb, "&": la and rb, "-": la and not rb, "^": la != rb}[op]
            if keep != inside:
                edges.append(x)
                inside = keep
        return Runs(tuple(edges))


@dataclass
class Group:
    name: str
    index: int
    header: int
    # One entry per occurrence, including repeated entries on the same line.
    lines: dict[int, list[int]] = field(default_factory=dict)
    runs: Runs = field(default_factory=lambda: Runs(()))

    def label(self):
        return {"index": self.index, "name": self.name, "header_line": self.header}


@dataclass
class Index:
    groups: list[Group]
    n: int
    sha256: str

    def resolve(self, token):
        if token.startswith("#"):
            index = int(token[1:])
            if index >= len(self.groups):
                raise Invalid(f"group index {token} outside 0..{len(self.groups) - 1}")
            return self.groups[index]
        name = json.loads(token) if token.startswith('"') else token
        found = [g for g in self.groups if g.name == name]
        if not found:
            raise Invalid(f"unknown group {name!r}")
        if len(found) > 1:
            refs = ", ".join(f"#{g.index}" for g in found)
            raise Invalid(f"ambiguous group {name!r}; choose one of {refs}")
        return found[0]


def valid_name(name):
    return name and name == name.strip() and all(c.isprintable() and c not in "[];" for c in name)


def load_index(path, n):
    digest = hashlib.sha256()
    groups = []
    with Path(path).open("rb") as stream:
        for lineno, raw in enumerate(stream, 1):
            digest.update(raw)
            try:
                text = raw.decode("utf-8").split(";", 1)[0].strip()
            except UnicodeDecodeError as exc:
                raise Invalid(f"{path}:{lineno}: expected UTF-8 text") from exc
            if not text:
                continue
            if text.startswith("["):
                match = re.fullmatch(r"\[([^\[\]]+)\]", text)
                if not match or not valid_name(name := match[1].strip()):
                    raise Invalid(f"{path}:{lineno}: invalid group header")
                groups.append(Group(name, len(groups), lineno))
                continue
            if not groups:
                raise Invalid(f"{path}:{lineno}: entries before first group")
            for token in text.split():
                if not re.fullmatch("[0-9]+", token) or len(token) > 16:
                    raise Invalid(f"{path}:{lineno}: invalid bead ID {token!r}")
                bead = int(token)
                if not 1 <= bead <= n:
                    raise Invalid(f"{path}:{lineno}: bead {bead} outside 1..{n}")
                groups[-1].lines.setdefault(bead, []).append(lineno)
    if not groups:
        raise Invalid(f"{path}: no group headers")
    for group in groups:
        group.runs = Runs.from_ids(group.lines)
    return Index(groups, n, digest.hexdigest())


def check_total(n):
    if not 1 <= n <= MAX_N:
        raise Invalid(f"particle count must be between 1 and {MAX_N}")
    return n


GRO_INTEGER_FIELD = re.compile(r" *[+-]?[0-9]+ *")
GRO_REAL = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")


def gro_count(path):
    """Validate a single GRO frame. Topology IDs are ordinal record positions."""
    with Path(path).open(encoding="utf-8") as stream:
        stream.readline()
        count_line = stream.readline().strip()
        if not re.fullmatch(r"\+?[0-9]+", count_line):
            raise Invalid(f"{path}:2: expected positive decimal particle count")
        digits = count_line.removeprefix("+").lstrip("0") or "0"
        if len(digits) > 10 or not 1 <= int(digits) <= MAX_N:
            raise Invalid(f"{path}:2: particle count outside 1..{MAX_N}")
        n = int(digits)
        for i in range(n):
            line = stream.readline().rstrip("\r\n")
            try:
                if not GRO_INTEGER_FIELD.fullmatch(line[:5]) or not GRO_INTEGER_FIELD.fullmatch(line[15:20]):
                    raise ValueError
                if not line[5:10].strip() or not line[10:15].strip():
                    raise ValueError
                tail = line[20:].rstrip()
                dots = [m.start() for m in re.finditer(r"\.", tail)]
                if len(dots) not in (3, 6):
                    raise ValueError
                width = dots[1] - dots[0]
                if width < 5 or len(tail) != len(dots) * width:
                    raise ValueError
                fields = [tail[j:j + width].strip() for j in range(0, len(tail), width)]
                precision = width - 5
                for j, number in enumerate(fields):
                    digits = precision + (j >= 3)
                    if not re.fullmatch(r"[+-]?[0-9]+\.[0-9]{" + str(digits) + "}", number):
                        raise ValueError
                    if not math.isfinite(float(number)):
                        raise ValueError
            except ValueError as exc:
                raise Invalid(f"{path}:{i+3}: malformed GRO particle record") from exc
        box = stream.readline().split()
        try:
            if len(box) not in (3, 9) or not all(GRO_REAL.fullmatch(v) and math.isfinite(float(v)) for v in box):
                raise ValueError
        except ValueError as exc:
            raise Invalid(f"{path}:{n+3}: expected 3 or 9 finite box values") from exc
        if any(line.strip() for line in stream):
            raise Invalid(f"{path}: expected a single GRO frame")
        return n


TOKEN = re.compile(r'\s*(?:(?P<name>"(?:[^"\\]|\\.)*"|[A-Za-z_][A-Za-z_0-9]*|#[0-9]{1,10})|(?P<op>[~&^|()\-]))')
PRECEDENCE = {"|": 1, "^": 2, "&": 3, "-": 3, "~": 4}


def tokens(text):
    pos = 0
    end = len(text.rstrip())
    while pos < end:
        match = TOKEN.match(text, pos)
        if not match:
            raise Invalid(f"invalid expression token at column {pos + 1}")
        yield match.lastgroup, match[match.lastgroup]
        pos = match.end()


def expression(text, index):
    """Shunting yard with explicit stacks; supports long and nested expressions."""
    values, ops, refs = [], [], {}
    universe = Runs((1, index.n + 1))
    want_value = True

    def apply():
        op = ops.pop()
        right = values.pop()
        left = universe if op == "~" else values.pop()
        values.append(left.combine(right, "-" if op == "~" else op))

    for kind, token in tokens(text):
        if want_value:
            if token in ("~", "("):
                ops.append(token)
            elif kind == "name":
                group = index.resolve(token)
                values.append(group.runs)
                refs[group.index] = group
                want_value = False
            else:
                raise Invalid(f"expected group, '~', or '(' before {token!r}")
        elif token == ")":
            while ops and ops[-1] != "(":
                apply()
            if not ops:
                raise Invalid("unmatched ')'")
            ops.pop()
        elif token in PRECEDENCE and token != "~":
            while ops and ops[-1] != "(" and PRECEDENCE[ops[-1]] >= PRECEDENCE[token]:
                apply()
            ops.append(token)
            want_value = True
        else:
            raise Invalid(f"expected binary operator before {token!r}")
    if want_value:
        raise Invalid("expected group or subexpression at end")
    while ops:
        if ops[-1] == "(":
            raise Invalid("unmatched '('")
        apply()
    return values.pop(), list(refs.values())


def selector(text, index):
    parts = list(tokens(text))
    if len(parts) != 1 or parts[0][0] != "name":
        raise Invalid(f"expected one group selector, got {text!r}")
    return index.resolve(parts[0][1])


def audit(groups, n, limit):
    """Sweep selected group boundaries; multiplicity counts unique groups."""
    events = [(1, -1), (n + 1, -1)]
    by_id = {g.index: g for g in groups}
    for g in groups:
        events.extend((x, g.index) for x in g.runs.bounds)
    active = set()
    bins = [0] * (len(groups) + 1)
    gaps, overlaps = [], []
    prev = 1
    for position, changes in groupby(sorted(events), key=lambda ev: ev[0]):
        count = len(active)
        bins[count] += position - prev
        if prev < position and count == 0:
            for bead in range(prev, min(position, prev + limit - len(gaps))):
                gaps.append(bead)
        if prev < position and count > 1:
            for bead in range(prev, min(position, prev + limit - len(overlaps))):
                memberships = [{**by_id[i].label(), "lines": by_id[i].lines[bead]} for i in sorted(active)]
                overlaps.append({"id": bead, "memberships": memberships})
        for _, index in changes:
            if index >= 0:
                active.symmetric_difference_update((index,))
        prev = position
    return {"groups": [g.label() for g in groups],
            "multiplicity_histogram": {str(k): v for k, v in enumerate(bins) if v},
            "gaps": bins[0], "gap_sample": gaps, "overlaps": sum(bins[2:]),
            "overlap_sample": overlaps, "exact_partition": bins[0] == 0 and not sum(bins[2:])}
