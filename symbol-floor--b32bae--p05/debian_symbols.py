"""Read a documented, literal subset of Debian source/binary symbols tables."""
from functools import cache
from pathlib import Path
import os
import re
import subprocess

PACKAGE = r"[a-z0-9][a-z0-9+.-]+"
TOKEN = r"[A-Za-z0-9_.$+:-]+"


def execute(args):
    return subprocess.run(args, text=True, capture_output=True,
                          env=dict(os.environ, LC_ALL="C"))


@cache
def version(value):
    if not value or value.startswith("-") or execute(["dpkg", "--validate-version", value]).returncode:
        raise ValueError(f"invalid Debian version {value!r}")
    return value


@cache
def compare(a, b):
    if a == b:
        return 0
    for op, outcome in [("lt", -1), ("eq", 0)]:
        code = execute(["dpkg", "--compare-versions", a, op, b]).returncode
        if code == 0:
            return outcome
        if code != 1:
            raise ValueError(f"dpkg could not compare {a!r}, {b!r}")
    return 1


@cache
def architecture(arch):
    if not re.fullmatch(r"[a-z0-9-]+", arch) or "any" in arch.split("-"):
        raise ValueError(f"expected concrete Debian architecture, got {arch!r}")
    result = execute(["dpkg-architecture", "-f", f"-a{arch}", "-qDEB_HOST_ARCH"])
    if result.returncode or result.stdout.strip() != arch:
        raise ValueError(f"unknown Debian architecture {arch!r}")


@cache
def matches(arch, pattern):
    result = execute(["dpkg-architecture", "-f", f"-a{arch}", f"-i{pattern}"])
    if result.returncode not in (0, 1):
        raise ValueError(result.stderr.strip())
    return result.returncode == 0


def project_tags(spec, arch):
    optional = False
    active = True
    for tag in spec.split("|") if spec else []:
        if tag == "optional":
            optional = True
        elif tag.startswith("arch="):
            patterns = re.split(r"[\s,]+", tag[5:].strip())
            if not all(re.fullmatch(r"!?[a-z0-9-]+", p) for p in patterns):
                raise ValueError(f"invalid arch list: {tag}")
            excluded = patterns[0].startswith("!")
            if any(p.startswith("!") != excluded for p in patterns):
                raise ValueError(f"unsupported mixed positive/negative arch list: {tag}")
            hit = any(matches(arch, p.lstrip("!")) for p in patterns)
            active = active and (not hit if excluded else hit)
        else:
            raise ValueError(f"unsupported symbol tag or pattern: {tag}")
    return active, optional


def diagnostic(kind, detail, **context):
    return {"kind": kind, "detail": detail, **context}


class Snapshot:
    def __init__(self, filename, arch):
        architecture(arch)
        self.arch = arch
        self.root = filename.resolve().parent
        self.files = {filename.resolve()}
        self.libs = {}
        self.issues = []
        self.current = None
        self.read(filename.resolve(), [], [])

    def read(self, path, stack, via):
        for number, raw in enumerate(path.read_text().splitlines(), 1):
            loc = {"file": str(path.relative_to(self.root)), "line": number}
            if via:
                loc["includes"] = via
            try:
                self.line(raw.rstrip(), loc, path, stack, via)
            except (ValueError, OSError) as exc:
                self.issues.append(diagnostic("snapshot", str(exc), source=loc,
                                              soname=self.current))

    def line(self, raw, loc, path, stack, via):
        if not raw or raw.startswith("#") and not raw.startswith("#include"):
            return
        if "#include" in raw and raw.lstrip().startswith(("(", "#include")):
            named = re.search(r'#include\s+"([^"]+)"', raw)
            if named:
                self.files.add((path.parent / named[1]).resolve())
            match = re.fullmatch(r'#include\s+"([^"]+)"', raw)
            if not match:
                raise ValueError("unsupported include syntax or tagged include")
            child = (path.parent / match[1]).resolve()
            if not child.is_relative_to(self.root):
                raise ValueError("include outside snapshot directory")
            if child in [*stack, path]:
                raise ValueError("include cycle")
            if not child.is_file():
                raise ValueError(f"missing include {match[1]}")
            self.read(child, [*stack, path], [*via, f"{loc['file']}:{loc['line']}"])
            return

        if not raw[0].isspace() and raw[0] not in "|*":
            header = re.fullmatch(r"(\S+)\s+(.+)", raw)
            self.current = None
            if not header:
                raise ValueError("malformed SONAME header")
            self.current, template = header.groups()
            if self.current in self.libs:
                raise ValueError("duplicate SONAME section outside supported subset")
            self.libs[self.current] = {"templates": [], "symbols": {}, "inactive": {},
                                       "build": {}}
            self.template(template, loc)
            return
        if self.current is None:
            raise ValueError("record without SONAME header")
        lib = self.libs[self.current]
        if raw.startswith("|"):
            self.template(raw[1:].strip(), loc)
        elif raw.startswith("*"):
            field, sep, value = raw[1:].strip().partition(":")
            if not sep:
                raise ValueError("malformed metadata")
            field = field.lower()
            if field in ("build-depends-package", "build-depends-packages"):
                packages = re.split(r"[,\s]+", value.strip())
                if not all(re.fullmatch(PACKAGE, p) for p in packages):
                    raise ValueError("invalid Build-Depends-Package(s) list")
                lib["build"][field] = [(p, loc) for p in packages]
            # Other metadata does not participate in this literal replay.
        else:
            symbol = re.fullmatch(rf"\s+(?:\(([^()]*)\))?({TOKEN}@{TOKEN})\s+(\S+)(?:\s+(\d+))?", raw)
            if not symbol:
                raise ValueError("unsupported literal symbol or pattern syntax")
            tags, key, ver, template = symbol.groups()
            active, optional = project_tags(tags, self.arch)
            row = {"version": version(ver), "template": int(template or 0),
                   "optional": optional, "tags": tags, "source": loc}
            if active:
                if key in lib["symbols"]:
                    raise ValueError(f"duplicate active symbol {key}")
                lib["symbols"][key] = row
            else:
                lib["inactive"].setdefault(key, []).append(row)

    def template(self, value, loc):
        match = re.fullmatch(rf"({PACKAGE})\s+#MINVER#", value)
        self.libs[self.current]["templates"].append((match[1] if match else None, loc))
        if not match:
            raise ValueError(f"unsupported dependency template {value!r}")
