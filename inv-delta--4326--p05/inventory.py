"""Read the binary Sphinx v2 wire format. All comparisons use expanded URIs."""

from dataclasses import dataclass
import hashlib
from pathlib import Path
import re
import zlib


class InputError(ValueError):
    """A diagnostic suitable for CLI output."""


@dataclass(frozen=True, slots=True)
class Inventory:
    project: str
    version: str
    entries: dict[tuple[str, str], str]
    sha256: str

    def metadata(self):
        return dict(project=self.project, version=self.version,
                    entries=len(self.entries), sha256=self.sha256)


MAX_COMPRESSED = 16 * 1024 * 1024
MAX_DECODED = 32 * 1024 * 1024
TOKEN = re.compile(r"\S+")
TAIL = re.compile(r"\s+(-?[0-9]+)\s+?(\S*)\s+(.*)")
OBJECT_TYPE = re.compile(r"[^:\s]+:\S+")


def parse_row(line, where):
    # A name can contain words and numbers. Locate the domain-qualified field
    # first so a numeric token inside a name cannot be mistaken for priority.
    for token in TOKEN.finditer(line):
        if token.start() == 0 or not OBJECT_TYPE.fullmatch(token.group()):
            continue
        tail = TAIL.fullmatch(line, token.end())
        if tail:
            name = line[:token.start()].rstrip()
            uri = tail[2]
            return (token.group(), name), uri[:-1] + name if uri.endswith("$") else uri
    raise InputError(f"{where}: malformed name, object type, priority, URI or display name")


def read_inventory(path: Path) -> Inventory:
    try:
        with path.open("rb") as source:
            data = source.read(MAX_COMPRESSED + 1)
    except OSError as exc:
        raise InputError(f"{path}: {exc.strerror}") from exc
    if len(data) > MAX_COMPRESSED:
        raise InputError(f"{path}: exceeds 16 MiB input limit")
    parts = data.split(b"\n", 4)
    if len(parts) != 5:
        raise InputError(f"{path}: incomplete v2 header")
    try:
        first, project, version, compression = (
            line.rstrip(b"\r").decode("utf-8") for line in parts[:4]
        )
    except UnicodeDecodeError as exc:
        raise InputError(f"{path}: header is not UTF-8") from exc
    if first != "# Sphinx inventory version 2":
        raise InputError(f"{path}: expected Sphinx inventory version 2")
    if not project.startswith("# Project:") or not version.startswith("# Version:"):
        raise InputError(f"{path}: missing Project or Version header")
    if "zlib" not in compression:
        raise InputError(f"{path}: missing zlib header")
    decoder = zlib.decompressobj()
    try:
        body = decoder.decompress(parts[4], MAX_DECODED + 1)
    except zlib.error as exc:
        raise InputError(f"{path}: invalid zlib stream ({exc})") from exc
    if len(body) > MAX_DECODED:
        raise InputError(f"{path}: expanded inventory exceeds 32 MiB")
    if not decoder.eof or decoder.unused_data:
        raise InputError(f"{path}: truncated zlib stream or trailing data")
    entries = {}
    for row_number, raw in enumerate(body.splitlines(), 1):
        where = f"{path}: inventory row {row_number}"
        if len(raw) > 8192:
            raise InputError(f"{where}: exceeds 8192 bytes")
        try:
            line = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise InputError(f"{where}: invalid UTF-8") from exc
        key, uri = parse_row(line.rstrip(), where)
        if key in entries and entries[key] != uri:
            raise InputError(f"{where}: conflicting destinations for {key!r}")
        entries[key] = uri
    return Inventory(project.removeprefix("# Project:").strip(),
                     version.removeprefix("# Version:").strip(), entries,
                     hashlib.sha256(data).hexdigest())
