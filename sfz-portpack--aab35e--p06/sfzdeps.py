"""Static SFZ dependency traversal. All reported paths are relative to the library root."""

from dataclasses import dataclass, field
from pathlib import Path
import re
import unicodedata


class PackError(ValueError):
    """An expected problem with a source instruction or package."""


BUILTINS = {"*silence", "*sine", "*triangle", "*saw", "*square", "*noise"}
DEVICE = re.compile(r"(?:con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\.|$)", re.I)
TOKEN = re.compile(r'"[^"]*"|<[^<>]+>|(?<![^\s>])([A-Za-z_][A-Za-z_0-9]*)[ \t]*=')
INCLUDE = re.compile(r'#include[ \t]+"([^"]+)"[ \t]*')


def portable_key(part):
    folded = unicodedata.normalize("NFC", part).casefold()
    return unicodedata.normalize("NFC", folded)


def spelling(path):
    return repr(path) if path.isascii() else f"{path!r} ({ascii(path)})"


def collision_message(variants):
    label = "case collision" if len({p.casefold() for p in variants}) == 1 else "Unicode normalization collision"
    details = []
    for name, sources in variants.items():
        refs = ", ".join(sorted(sources)) if sources else "on disk"
        details.append(f"{spelling(name)} [{refs}]")
    return label + ": " + " <> ".join(details)


class PathSpellings:
    def __init__(self):
        self.entries = {}
        self.conflicts = {}

    def record(self, path, location=None):
        name = path.as_posix()
        key = tuple(portable_key(p) for p in path.parts)
        variants = self.entries.setdefault(key, {})
        sources = variants.setdefault(name, set())
        if location:
            sources.add(location)
        if len(variants) > 1:
            self.conflicts[key] = variants

    def check(self):
        for variants in self.conflicts.values():
            sources = sorted({source for refs in variants.values() for source in refs})
            location = sources[0] if sources else "library"
            raise PackError(f"{location}: {collision_message(variants)}")


def valid_component(component):
    return (bool(component) and component not in (".", "..")
            and not component.endswith((" ", "."))
            and not DEVICE.match(component)
            and not any(c in '<>:"|?*\\/' or ord(c) < 32 for c in component))


def relative_target(root, base, value, location, *, spellings, directory=False, visited=None):
    value = value.replace("\\", "/")
    if not value or value.startswith("/") or "$" in value or re.match(r"^[A-Za-z]:", value):
        raise PackError(f"{location}: expected a literal relative path, got {value!r}")
    current = base
    components = value.split("/")
    if not directory and not components[-1]:
        raise PackError(f"{location}: expected a file, got {value!r}")
    for part in components:
        if visited is not None and current.is_dir() and current != root:
            visited.add(current.relative_to(root).as_posix())
        if not current.is_dir():
            raise PackError(f"{location}: expected directory {current.relative_to(root)}")
        if part in ("", "."):
            continue
        if part == "..":
            if current == root:
                raise PackError(f"{location}: path leaves library root: {value!r}")
            current = current.parent
            continue
        if not valid_component(part):
            raise PackError(f"{location}: non-portable path component {part!r}")
        parent = current.relative_to(root)
        matches = sorted(p.name for p in current.iterdir() if portable_key(p.name) == portable_key(part))
        if not matches:
            raise PackError(f"{location}: missing {value!r} (component {part!r})")
        if len(matches) > 1:
            for name in matches:
                spellings.record(parent / name)
        spellings.record(parent / part, location)
        if part not in matches:
            if len(matches) > 1:
                spellings.check()
            physical = matches[0]
            if unicodedata.normalize("NFC", physical) != unicodedata.normalize("NFC", part):
                raise PackError(f"{location}: case mismatch: wrote {part!r}, found {physical!r}")
            if not (current / part).exists():
                raise PackError(f"{location}: normalization mismatch: wrote {spelling(part)}, found {spelling(physical)}")
        current = current / part
        if current.is_symlink():
            raise PackError(f"{location}: symbolic link in path {value!r}")
    exists = current.is_dir() if directory else current.is_file()
    if not exists:
        kind = "directory" if directory else "file"
        raise PackError(f"{location}: expected a {kind}: {value!r}")
    if visited is not None and directory and current != root:
        visited.add(current.relative_to(root).as_posix())
    return current


def source_lines(path, display):
    try:
        data = path.read_bytes()
        source = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        number = data[:exc.start].count(b"\n") + 1
        raise PackError(f"{display}:{number}: expected UTF-8 SFZ text") from exc
    block_start = None
    for number, line in enumerate(source.splitlines(), 1):
        chars = []
        i = 0
        quoted = False
        while i < len(line):
            if block_start is not None:
                end = line.find("*/", i)
                if end < 0:
                    break
                i = end + 2
                block_start = None
            elif line[i] == '"':
                quoted = not quoted
                chars.append(line[i])
                i += 1
            elif not quoted and line.startswith("//", i):
                break
            elif not quoted and line.startswith("/*", i):
                chars.append(" ")
                block_start = number
                i += 2
            else:
                chars.append(line[i])
                i += 1
        if quoted:
            raise PackError(f"{display}:{number}: unclosed quote")
        yield number, "".join(chars).strip()
    if block_start is not None:
        raise PackError(f"{display}:{block_start}: unclosed block comment")


def instructions(path, display):
    for number, line in source_lines(path, display):
        here = f"{display}:{number}"
        if "$" in line:
            raise PackError(f"{here}: macros are outside the literal-path subset")
        if line.startswith("#"):
            match = INCLUDE.fullmatch(line)
            if not match:
                raise PackError(f"{here}: unsupported or malformed preprocessor directive")
            yield number, "include", match[1]
            continue
        unquoted = re.sub(r'"[^"]*"', "", line)
        if re.search(r"(?:^|[\s>])#\w", unquoted):
            raise PackError(f"{here}: put preprocessor directives on their own line")
        markers = [m for m in TOKEN.finditer(line) if not m[0].startswith('"')]
        for i, marker in enumerate(markers):
            op = marker[1]
            if op not in ("sample", "default_path"):
                continue
            end = markers[i + 1].start() if i + 1 < len(markers) else len(line)
            value = line[marker.end():end].strip()
            if '"' in value:
                match = re.fullmatch(r'"([^"]*)"', value)
                if not match:
                    raise PackError(f"{here}: malformed quoted {op} value")
                value = match[1]
            yield number, op, value


@dataclass
class Analysis:
    entry: str
    directories: set = field(default_factory=set)
    roles: dict = field(default_factory=dict)
    references: set = field(default_factory=set)

    def add(self, name, role):
        self.roles.setdefault(name, set()).add(role)


def analyze(library, entry):
    root = Path(library).resolve()
    if not root.is_dir():
        raise PackError(f"library root is not a directory: {root}")
    spellings = PathSpellings()
    entry_file = relative_target(root, root, entry, "entry:1", spellings=spellings)
    directories = {parent.relative_to(root).as_posix() for parent in entry_file.parents
                   if parent != root and root in parent.parents}
    top = entry_file.parent
    result = Analysis(entry_file.relative_to(root).as_posix(), directories)
    parsed = {}
    completed = {}
    active = []

    def walk(mapping, prefix):
        display = mapping.relative_to(root).as_posix()
        result.add(display, "mapping")
        key = (mapping, prefix)
        if key in completed:
            return completed[key]
        active.append(mapping)
        if mapping not in parsed:
            parsed[mapping] = list(instructions(mapping, display))
        for line, op, value in parsed[mapping]:
            here = f"{display}:{line}"
            if op == "default_path":
                prefix = relative_target(root, top, value, here, directory=True, visited=directories, spellings=spellings) if value else top
            elif op == "include":
                dest = relative_target(root, top, value, here, visited=directories, spellings=spellings)
                name = dest.relative_to(root).as_posix()
                result.references.add((display, line, op, name))
                if dest in active:
                    trace = [p.relative_to(root).as_posix() for p in active] + [name]
                    raise PackError(f"{here}: include cycle: {' -> '.join(trace)}")
                if len(active) >= 200:
                    raise PackError(f"{here}: include depth exceeds 200")
                prefix = walk(dest, prefix)
            elif value.startswith("*"):
                if value not in BUILTINS:
                    raise PackError(f"{here}: unknown built-in sample {value!r}")
                result.references.add((display, line, "builtin", value))
            else:
                dest = relative_target(root, prefix, value, here, visited=directories, spellings=spellings)
                name = dest.relative_to(root).as_posix()
                result.add(name, "sample")
                result.references.add((display, line, op, name))
        active.pop()
        completed[key] = prefix
        return prefix

    walk(entry_file, top)
    spellings.check()
    return result
