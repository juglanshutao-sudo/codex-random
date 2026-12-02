"""Single native-architecture Debian binary package model and installability search."""
from __future__ import annotations

import gzip
import lzma
import re
import zlib
from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

NAME = r"[a-z0-9][a-z0-9+.\-]+"
VERSION = r"(?:[0-9]+:)?[0-9][A-Za-z0-9.+~:\-]*"
ATOM = re.compile(rf"({NAME})(?:\s*\(\s*(<<|<=|=|>=|>>)\s*({VERSION})\s*\))?")
RELATIONS = {"depends", "pre-depends", "conflicts", "breaks", "provides"}


def split_version(value):
    epoch, _, remainder = value.partition(":")
    if not _:
        epoch, remainder = "0", epoch
    base, dash, revision = remainder.rpartition("-")
    return epoch.lstrip("0"), base if dash else remainder, revision if dash else "0"


def part_compare(a, b):
    def order(char):
        if char == "~":
            return -1
        if not char or char.isdigit():
            return 0
        return ord(char) if char.isalpha() else ord(char) + 256

    i = j = 0
    while i < len(a) or j < len(b):
        while (i < len(a) and not a[i].isdigit()) or (j < len(b) and not b[j].isdigit()):
            ca, cb = a[i:i+1], b[j:j+1]
            diff = order(ca) - order(cb)
            if diff:
                return diff
            i += bool(ca)
            j += bool(cb)
        while a[i:i+1] == "0":
            i += 1
        while b[j:j+1] == "0":
            j += 1
        m, n = i, j
        while m < len(a) and a[m].isdigit():
            m += 1
        while n < len(b) and b[n].isdigit():
            n += 1
        if m-i != n-j:
            return (m-i) - (n-j)
        if a[i:m] != b[j:n]:
            return 1 if a[i:m] > b[j:n] else -1
        i, j = m, n
    return 0


@lru_cache(maxsize=16384)
def compare(a, b):
    ea, ua, ra = split_version(a)
    eb, ub, rb = split_version(b)
    return ((len(ea) - len(eb)) or ((ea > eb) - (ea < eb))
            or part_compare(ua, ub) or part_compare(ra, rb))


def validate_version(value):
    if not re.fullmatch(VERSION, value):
        raise ValueError(f"invalid Debian version {value!r}")
    if ":" in value:
        epoch, remainder = value.split(":", 1)
        digits = epoch.lstrip("0")
        if (not epoch.isdigit() or len(digits) > 10 or
                (len(digits) == 10 and digits > "2147483647")):
            raise ValueError(f"invalid epoch in {value!r}")
        if not re.match(r"[0-9]", remainder):
            raise ValueError(f"upstream version must start with a digit in {value!r}")
    if "-" in value and not re.fullmatch(r"[A-Za-z0-9+.~]+", value.rsplit("-", 1)[1]):
        raise ValueError(f"invalid Debian revision in {value!r}")
    return value


@dataclass(frozen=True)
class Atom:
    name: str
    op: str | None = None
    version: str | None = None

    def accepts(self, offered):
        if not self.op:
            return True
        if offered is None:
            return False
        c = compare(offered, self.version)
        return {"<<": c < 0, "<=": c <= 0, "=": c == 0, ">=": c >= 0, ">>": c > 0}[self.op]

    def __str__(self):
        return self.name if not self.op else f"{self.name} ({self.op} {self.version})"


def relation(value, kind):
    if not value:
        return ()
    clauses = []
    for group in value.split(","):
        atoms = []
        for part in group.split("|"):
            match = ATOM.fullmatch(part.strip())
            if not match:
                raise ValueError(f"unsupported {kind} relation {part.strip()!r}")
            atom = Atom(*match.groups())
            if atom.version:
                validate_version(atom.version)
            if kind == "provides" and atom.op not in (None, "="):
                raise ValueError(f"unsupported versioned Provides {atom}")
            atoms.append(atom)
        if kind not in ("pre-depends", "depends") and len(atoms) != 1:
            raise ValueError(f"alternatives in {kind} are unsupported")
        clauses.append(tuple(atoms))
    return tuple(clauses)


@dataclass(frozen=True)
class Package:
    name: str
    version: str
    arch: str
    needs: tuple
    conflicts: tuple
    provides: tuple
    essential: bool

    def offers(self):
        yield self.name, self.version
        for atom in self.provides:
            yield atom.name, atom.version

    def satisfies(self, atom):
        return any(name == atom.name and atom.accepts(version) for name, version in self.offers())

    def stanza(self):
        fields = [("Package", self.name), ("Version", self.version), ("Architecture", self.arch)]
        if self.essential:
            fields.append(("Essential", "yes"))
        if self.needs:
            fields.append(("Depends", ", ".join(" | ".join(map(str, group)) for group in self.needs)))
        if self.conflicts:
            fields.append(("Conflicts", ", ".join(map(str, self.conflicts))))
        if self.provides:
            fields.append(("Provides", ", ".join(map(str, self.provides))))
        return "\n".join(f"{key}: {value}" for key, value in fields)


def parse(text, arch="amd64"):
    packages = {}
    for block in re.split(r"\n(?:[ \t]*\n)+", text.replace("\r\n", "\n").strip("\n")):
        if not block.strip():
            continue
        fields, last = {}, None
        for line in block.splitlines():
            if line.startswith((" ", "\t")) and last:
                fields[last] += " " + line.strip()
            else:
                key, sep, value = line.partition(":")
                last = key.lower()
                if not sep or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]*", key) or last in fields:
                    raise ValueError(f"malformed/duplicate control field {key!r}")
                fields[last] = value.strip()
        name = fields.get("package", "")
        try:
            if not re.fullmatch(NAME, name):
                raise ValueError("invalid package name")
            version = validate_version(fields.get("version", ""))
            machine = fields.get("architecture")
            if machine not in (arch, "all"):
                raise ValueError(f"architecture {machine!r} outside {arch}/all")
            if name in packages:
                raise ValueError("multiple stanzas for this binary name")
            essential = fields.get("essential", "no").lower()
            if essential not in ("yes", "no"):
                raise ValueError(f"invalid Essential value {essential!r}")
            rel = {kind: relation(fields.get(kind), kind) for kind in sorted(RELATIONS)}
            packages[name] = Package(name, version, machine, rel["pre-depends"] + rel["depends"],
                                     tuple(row[0] for row in rel["conflicts"] + rel["breaks"]),
                                     tuple(row[0] for row in rel["provides"]), essential == "yes")
        except ValueError as exc:
            raise ValueError(f"{name or '<stanza>'}: {exc}") from exc
    return packages


def read(path, arch):
    path = Path(path)
    opener = {".xz": lzma.open, ".gz": gzip.open}.get(path.suffix, open)
    try:
        with opener(path, "rt", encoding="utf-8") as stream:
            return parse(stream.read(), arch)
    except (OSError, ValueError, EOFError, lzma.LZMAError, zlib.error) as exc:
        raise ValueError(f"{path}: {exc}") from exc


class Universe:
    def __init__(self, packages):
        self.packages = packages
        self.offers = defaultdict(list)
        for p in packages.values():
            for name, version in p.offers():
                self.offers[name].append((p.name, version))

    def candidates(self, group):
        return sorted({pkg for atom in group for pkg, version in self.offers.get(atom.name, ())
                       if atom.accepts(version)})

    def check(self, target, chosen, essential=False):
        """Check an emitted witness directly against each relation, independently of search."""
        if target not in chosen or not chosen <= self.packages.keys():
            return False
        if essential and any(p.essential and p.name not in chosen for p in self.packages.values()):
            return False
        active = [self.packages[n] for n in chosen]
        return all(
            all(any(q.satisfies(atom) for q in active for atom in group) for group in p.needs)
            and all(not q.satisfies(atom) for q in active if q != p for atom in p.conflicts)
            for p in active)

    def solve(self, target, essential=False):
        if target not in self.packages:
            return {"ok": False, "reason_samples": [f"target {target} absent"], "states": 0}
        required = {target}
        if essential:
            required.update(p.name for p in self.packages.values() if p.essential)
        stack, visited, reasons = [frozenset(required)], set(), {}
        while stack:
            selected = stack.pop()
            if selected in visited:
                continue
            visited.add(selected)
            branches = None
            failure = None
            for name in sorted(selected):
                pkg = self.packages[name]
                for atom in pkg.conflicts:
                    clashes = (selected - {name}).intersection(self.candidates([atom]))
                    if clashes:
                        failure = f"{name} conflicts with {min(clashes)} via {atom}"
                        break
                if failure:
                    break
                for group in pkg.needs:
                    options = self.candidates(group)
                    if selected.intersection(options):
                        continue
                    if not options:
                        failure = f"{name} requires {' | '.join(map(str, group))}; no candidate"
                        break
                    if branches is None or len(options) < len(branches):
                        branches = options
                if failure:
                    break
            if failure:
                if len(reasons) < 20:
                    reasons[failure] = None
                continue
            if branches is None:
                if not self.check(target, selected, essential):
                    raise RuntimeError("internal witness validation failed")
                return {"ok": True, "plan": {n: self.packages[n].version for n in sorted(selected)},
                        "states": len(visited)}
            stack.extend(selected | {candidate} for candidate in reversed(branches))
        return {"ok": False, "reason_samples": list(reasons), "states": len(visited)}
