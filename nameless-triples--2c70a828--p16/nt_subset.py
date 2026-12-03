"""A line-oriented, explicitly restricted UTF-8 N-Triples profile."""
import re

# Generic ASCII URI syntax with registered-name authorities only.
REG_CHAR = r"(?:[A-Za-z0-9_~.!$&'()*+,;=\-]|%[0-9A-Fa-f]{2})"
PCHAR = rf"(?:{REG_CHAR}|[:@])"
AUTHORITY = rf"//{REG_CHAR}*(?::[0-9]+)?(?:/{PCHAR}*)*"
PATH = rf"(?:{AUTHORITY}|/(?!/)(?:{PCHAR}|/)*|(?:{PCHAR}+(?:/{PCHAR}*)*)?)"
QUERY = rf"(?:{PCHAR}|[/?])*"
IRI = rf"<[A-Za-z][A-Za-z0-9+.\-]*:{PATH}(?:\?{QUERY})?(?:#{QUERY})?>"
BLANK = r"_:[A-Za-z0-9_][A-Za-z0-9_\-]*"
ESCAPE = r"""\\(?:[tbnrf"'\\]|u[0-9a-fA-F]{4}|U[0-9a-fA-F]{8})"""
QUOTED = rf'"(?:[^"\\\x00-\x1f]|{ESCAPE})*"'
# Primary language of two or three letters, optionally followed by an alpha region.
LANG = r"@[A-Za-z]{2,3}(?:-[A-Za-z]{2})?"
LITERAL = rf"{QUOTED}(?:{LANG}|\^\^{IRI})?"
ROW = re.compile(rf"[ \t]*({IRI}|{BLANK})[ \t]+({IRI})[ \t]+({IRI}|{BLANK}|{LITERAL})[ \t]*\.[ \t]*(?:#.*)?")
ESCAPES = {"t": "\t", "b": "\b", "n": "\n", "r": "\r", "f": "\f",
           '"': '"', "'": "'", "\\": "\\"}
ENCODE = {char: "\\" + key for key, char in ESCAPES.items() if key != "'"}
XSD_STRING = "^^<http://www.w3.org/2001/XMLSchema#string>"
RDF_LANG = "^^<http://www.w3.org/1999/02/22-rdf-syntax-ns#langString>"


def normalize_literal(token):
    end = token.rindex('"')
    suffix = token[end + 1:]
    if suffix == RDF_LANG:
        raise ValueError("rdf:langString requires a language tag")
    if suffix.startswith("@"):
        suffix = suffix.lower()
    if suffix == XSD_STRING:
        suffix = ""

    def decode(match):
        escape = match[0][1:]
        if escape in ESCAPES:
            return ESCAPES[escape]
        code = int(escape[1:], 16)
        if code > 0x10ffff or 0xd800 <= code <= 0xdfff:
            raise ValueError("invalid Unicode scalar")
        return chr(code)

    raw = re.sub(ESCAPE, decode, token[1:end])
    chars = []
    for char in raw:
        if char in ENCODE:
            chars.append(ENCODE[char])
        elif ord(char) < 32 or ord(char) == 127:
            chars.append(f"\\u{ord(char):04X}")
        else:
            chars.append(char)
    return '"' + "".join(chars) + '"' + suffix


def parse(stream):
    """Return each unique normalized triple with all of its original line numbers."""
    rows = {}
    for number, line in enumerate(stream, start=1):
        line = line.rstrip("\r\n")
        if not line.strip(" \t") or line.lstrip(" \t").startswith("#"):
            continue
        match = ROW.fullmatch(line)
        if not match:
            raise ValueError(f"line {number}: expected one supported N-Triples statement")
        s, p, o = match.groups()
        if o.startswith('"'):
            try:
                o = normalize_literal(o)
            except ValueError as exc:
                raise ValueError(f"line {number}: {exc}") from exc
        rows.setdefault((s, p, o), []).append(number)
    return rows
