"""Read a UTF-8 PO catalog while retaining field lines, indexes, and flags."""
from dataclasses import dataclass, field
import re


class CatalogError(ValueError):
    def __init__(self, line, message):
        self.line = line
        super().__init__(message)


@dataclass
class Entry:
    fields: dict = field(default_factory=dict)
    lines: dict = field(default_factory=dict)
    flags: set = field(default_factory=set)
    header_chunks: list = field(default_factory=list)


FIELD = re.compile(r"(msgid_plural|msgid|msgctxt|msgstr(?:\[([0-9]+)\])?)\s+(.+)")
ESCAPE = {ord(k): ord(v) for k, v in zip('abfnrtv?\'"\\', '\a\b\f\n\r\t\v?\'"\\')}


def fragment(s, line):
    if len(s) < 2 or s[0] != '"' or s[-1] != '"':
        raise CatalogError(line, "expected a quoted PO string")
    body = s[1:-1].encode("utf-8")
    result = bytearray()
    i = 0
    while i < len(body):
        c = body[i]
        i += 1
        if c == ord('"') or c == 0:
            raise CatalogError(line, "unescaped quote or NUL")
        if c != 92:
            result.append(c)
            continue
        if i >= len(body):
            raise CatalogError(line, "incomplete escape")
        c = body[i]
        i += 1
        if c in ESCAPE:
            result.append(ESCAPE[c])
        elif 48 <= c <= 55 or c == ord("x"):
            if c == ord("x"):
                match = re.match(rb"[a-fA-F0-9]+", body[i:])
                if not match or len(match[0]) > 2:
                    raise CatalogError(line, "invalid hexadecimal byte escape")
                digits = match[0]
                i += len(digits)
                b = int(digits, 16)
            else:
                digits = re.match(rb"[0-7]{0,2}", body[i:])[0]
                i += len(digits)
                b = int(bytes([c]) + digits, 8)
            if not 0 < b <= 255:
                raise CatalogError(line, "invalid escaped byte")
            result.append(b)
        else:
            raise CatalogError(line, "unknown PO string escape")
    return result


def entries(text):
    current, active = Entry(), None

    def finish():
        for key, blob in current.fields.items():
            try:
                current.fields[key] = blob.decode("utf-8")
            except UnicodeDecodeError:
                raise CatalogError(current.lines[key], "invalid UTF-8 in PO field") from None
        if "msgid" not in current.fields:
            raise CatalogError(min(current.lines.values()), "entry missing msgid")
        return current

    for line, raw in enumerate(text.split("\n"), 1):
        s = raw.strip()
        # GNU PO ignores physical blank lines, including between adjacent fragments.
        if not s:
            continue
        if s.startswith("#"):
            if current.fields:
                yield finish()
                current, active = Entry(), None
            if s.startswith("#,"):
                current.flags.update(flag.strip() for flag in s[2:].split(","))
            elif s.startswith("#~"):
                current.flags.clear()
            continue
        if s.startswith('"'):
            if active is None:
                raise CatalogError(line, "orphan PO continuation")
            part = fragment(s, line)
            if active == "msgstr" and not current.fields.get("msgid", True):
                current.header_chunks.append((line, len(part)))
            current.fields[active].extend(part)
            continue
        m = FIELD.fullmatch(s)
        if not m:
            raise CatalogError(line, "unknown or malformed PO directive")
        name, index, quoted = m.groups()
        if (name == "msgctxt" and current.fields) or (name == "msgid" and "msgid" in current.fields):
            yield finish()
            current = Entry()
        key = name
        if index is not None:
            if len(index) > 9:
                raise CatalogError(line, "plural index exceeds nine digits")
            key = int(index)
        if name != "msgctxt" and name != "msgid" and "msgid" not in current.fields:
            raise CatalogError(line, f"{name} occurs before msgid")
        if name == "msgid_plural" and any(k == "msgstr" or isinstance(k, int) for k in current.fields):
            raise CatalogError(line, "msgid_plural occurs after translation")
        if key in current.fields:
            raise CatalogError(line, f"duplicate {name} (first at line {current.lines[key]})")
        active = key
        current.lines[key] = line
        current.fields[key] = fragment(quoted, line)
        if key == "msgstr" and not current.fields.get("msgid", True):
            current.header_chunks.append((line, len(current.fields[key])))
    if current.fields:
        yield finish()


def rule_line(header):
    """Locate the physical PO line that starts the decoded header field."""
    encoded = header.fields["msgstr"].encode("utf-8")
    match = re.search(rb"(?im)^Plural-Forms[ \t]*:", encoded)
    if match:
        offset = match.start()
        for line, size in header.header_chunks:
            if offset < size:
                return line
            offset -= size
    return header.lines["msgstr"]
