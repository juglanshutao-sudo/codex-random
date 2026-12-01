"""Reader/writer for single-domain UTF-8 gettext PO text catalogs."""
import re
from pathlib import Path

from reconcile import Entry


class CatalogError(ValueError):
    pass


FIELD = re.compile(r'(msgctxt|msgid_plural|msgid|msgstr(?:\[([0-9]+)\])?)\s+(.+)')
ESCAPES = {'"':'"', '\\':'\\', 'n':'\n', 'r':'\r', 't':'\t', 'a':'\a',
           'b':'\b', 'f':'\f', 'v':'\v', '?':'?', "'":"'"}
ENCODE = {value: '\\' + key for key, value in ESCAPES.items() if key not in ("?", "'")}


def unquote(text):
    if len(text) < 2 or text[0] != '"' or text[-1] != '"':
        raise CatalogError("expected one double-quoted PO string")
    result = []
    i = 1
    while i < len(text) - 1:
        char = text[i]
        if char == '\\':
            i += 1
            if i >= len(text) - 1 or text[i] not in ESCAPES:
                raise CatalogError("unsupported or unfinished PO escape")
            char = ESCAPES[text[i]]
        elif char == '"' or ord(char) < 32 and char != '\t':
            raise CatalogError("unescaped quote or control character")
        result.append(char)
        i += 1
    return ''.join(result)


def quote(text):
    return '"' + ''.join(ENCODE.get(char, char) for char in text) + '"'


def read_entries(path):
    entries = []
    seen = set()
    fields = {}
    comments = []
    flags = []
    previous_field = None
    obsolete = None
    start = 0
    num = 0

    def finish():
        nonlocal fields, comments, flags, previous_field, obsolete, start
        if not fields:
            return
        if "msgid" not in fields:
            raise CatalogError(f"entry at line {start} has no msgid")
        is_plural = "msgid_plural" in fields
        indices = {k: v for k, v in fields.items() if isinstance(k, int)}
        if is_plural and ("msgstr" in fields or not indices):
            raise CatalogError(f"plural entry at line {start} needs indexed msgstr")
        if not is_plural and ("msgstr" not in fields or indices):
            raise CatalogError(f"singular entry at line {start} needs msgstr")
        entry = Entry(fields["msgid"], fields.get("msgctxt"), fields.get("msgid_plural"),
                      indices if is_plural else {0: fields["msgstr"]},
                      comments, flags, bool(obsolete), start)
        identity = entry.context, entry.msgid
        if not entry.obsolete:
            if identity in seen:
                raise CatalogError(f"duplicate active key {identity!r} at line {start}")
            seen.add(identity)
        entries.append(entry)
        fields, comments, flags, previous_field, obsolete, start = {}, [], [], None, None, 0

    try:
        with Path(path).open(encoding="utf-8-sig") as stream:
            for num, raw in enumerate(stream, 1):
                line = raw.strip()
                if not line:
                    finish()
                    continue
                archived = line.startswith("#~")
                if line.startswith("#~|"):
                    line = "#|" + line[3:]
                elif archived:
                    line = line[2:].lstrip()
                if line.startswith("#"):
                    finish()
                    if line.startswith("#,"):
                        flags.extend(f.strip() for f in line[2:].split(",") if f.strip())
                    elif line == "#" or line.startswith(("# ", "#\t", "#:", "#.", "#|")):
                        comments.append(line)
                    else:
                        raise CatalogError("unsupported PO comment syntax")
                    continue
                if line.startswith('"'):
                    if previous_field is None or obsolete != archived:
                        raise CatalogError("orphan continuation")
                    fields[previous_field] += unquote(line)
                    continue
                match = FIELD.fullmatch(line)
                if not match:
                    raise CatalogError("unknown PO directive")
                name, index, value = match.groups()
                if name in ("msgid", "msgctxt") and any(
                    isinstance(key, int) or key == "msgstr" for key in fields
                ):
                    finish()
                if not fields:
                    obsolete, start = archived, num
                if obsolete != archived:
                    raise CatalogError("mixed active and obsolete fields")
                key = int(index) if index is not None else name
                if key in fields:
                    raise CatalogError(f"duplicate field {name}")
                if name == "msgctxt" and fields or name != "msgctxt" and name != "msgid" and "msgid" not in fields:
                    raise CatalogError(f"unexpected field order for {name}")
                fields[key] = unquote(value)
                previous_field = key
        finish()
        if comments or flags:
            raise CatalogError("trailing comments without an entry")
        headers = [e for e in entries if e.is_header and not e.obsolete]
        if len(headers) != 1 or entries[0] is not headers[0]:
            raise CatalogError("a leading gettext header is required")
        return entries
    except (CatalogError, UnicodeError, ValueError) as exc:
        raise CatalogError(f"{path}:{num}: {exc}") from exc


def serialize(entries):
    blocks = []
    for entry in entries:
        prefix = "#~ " if entry.obsolete else ""
        lines = [("#~|" + c[2:] if entry.obsolete and c.startswith("#|") else c)
                 for c in entry.comments]
        if entry.flags:
            lines.append("#, " + ", ".join(entry.flags))
        def write(name, value):
            if '\n' not in value:
                lines.append(prefix + name + " " + quote(value))
                return
            lines.append(prefix + name + ' ""')
            parts = value.split('\n')
            for idx, part in enumerate(parts):
                last = idx == len(parts) - 1
                if part or not last:
                    lines.append(prefix + quote(part if last else part + '\n'))
        if entry.context is not None:
            write("msgctxt", entry.context)
        write("msgid", entry.msgid)
        if entry.plural is not None:
            write("msgid_plural", entry.plural)
            for idx, value in sorted(entry.translations.items()):
                write(f"msgstr[{idx}]", value)
        else:
            write("msgstr", entry.translations[0])
        blocks.append('\n'.join(lines))
    return '\n\n'.join(blocks) + '\n'


def metadata(header, source, template=False):
    text = header.translations[0]
    charset = re.search(r'^Content-Type:[^\n]*\bcharset=([^;\s]+)', text, re.I | re.M)
    allowed = ("utf-8", "utf8", "charset") if template else ("utf-8", "utf8")
    if charset and charset[1].strip('"').lower() not in allowed:
        raise CatalogError(f"{source}: unsupported declared charset {charset[1]}")
    rules = re.findall(r'^Plural-Forms:[ \t]*([^\n]*)', text, re.I | re.M)
    if template or not rules:
        return None
    count = re.search(r'(?:^|;)\s*nplurals\s*=\s*(\d+)\s*;', rules[0])
    if len(rules) != 1 or not count or not 1 <= int(count[1]) <= 64:
        raise CatalogError(f"{source}: expected one Plural-Forms header with nplurals from 1 to 64")
    return int(count[1])
