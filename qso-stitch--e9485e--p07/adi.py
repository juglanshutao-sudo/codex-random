"""Length-delimited ASCII ADI input and output. Read bytes to retain CRLF in values."""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import re


class LogError(ValueError):
    """The operator can correct an input or use a fresh output path."""


@dataclass(frozen=True)
class Field:
    name: str
    type: str
    value: str

    def tag(self):
        suffix = ":" + self.type if self.type else ""
        return f"<{self.name}:{len(self.value)}{suffix}>{self.value}"


@dataclass
class Log:
    path: Path
    digest: str
    raw_header: str
    header: dict
    records: list


# Application and user field names may include interior spaces and punctuation.
TAG = re.compile(r"<([^<>:,{}\x00-\x1f\x7f]+):([0-9]+)(?::([A-Za-z]))?>")
END = re.compile(r"<(eoh|eor)>", re.I)


def read(path):
    data = path.read_bytes()
    try:
        s = data.decode("ascii")
    except UnicodeDecodeError as error:
        raise LogError(f"{path}: byte {error.start}: ADI expects ASCII; export ASCII ADI from your logger") from error
    pos = 0
    header = {}
    raw_header = ""
    current = {}
    records = []

    def bad(offset, message):
        line = s.count("\n", 0, offset) + 1
        raise LogError(f"{path}: byte {offset}, line {line}: {message}")

    while (start := s.find("<", pos)) >= 0:
        end = END.match(s, start)
        if end:
            pos = end.end()
            if end[1].upper() == "EOH":
                if records or raw_header or (s.startswith("<") and current and
                        not all(k in {"ADIF_VER", "CREATED_TIMESTAMP", "PROGRAMID", "PROGRAMVERSION"}
                                or k.startswith(("USERDEF", "APP_")) for k in current)):
                    bad(start, "unexpected EOH among QSO records")
                header, raw_header = current, s[:pos]
            else:
                if not current:
                    bad(start, "EOR without any fields")
                records.append(current)
            current = {}
            continue
        match = TAG.match(s, start)
        if not match:
            bad(start, "malformed or truncated tag; inspect the last field length and this position")
        name, length, dtype = match.groups()
        if name != name.strip():
            bad(start, "field name has leading or trailing space")
        key = name.upper()
        if key in current:
            bad(start, f"duplicate field {name!r} in one header/record")
        digits = length.lstrip("0") or "0"
        remaining = len(s) - match.end()
        if len(digits) > len(str(remaining)) or int(digits) > remaining:
            bad(start, f"truncated {name!r} payload (declared {length}, available {remaining})")
        pos = match.end() + int(digits)
        current[key] = Field(name, dtype or "", s[match.end():pos])
    if current:
        bad(len(s), "missing EOR or EOH after final field")
    if not raw_header and not records:
        bad(0, "no ADI header or QSO record found")
    return Log(path, sha256(data).hexdigest(), raw_header, header, records)


def definitions(logs):
    """Renumber USERDEFn by declared field name; incompatible schemas cannot share an ADI."""
    by_name = {}
    typed_apps = {}
    for log in logs:
        for key, field in log.header.items():
            if not re.fullmatch(r"USERDEF[1-9][0-9]*", key):
                continue
            name, _, values = field.value.partition(",")
            if not name or name.strip() != name:
                raise LogError(f"{log.path}: invalid {key} definition")
            schema = (values, field.type.upper())
            prior = by_name.get(name.upper())
            if prior and prior[0] != schema:
                raise LogError(f"incompatible USERDEF declarations for {name}; rename the custom field in a source copy")
            by_name.setdefault(name.upper(), (schema, field))
        for index, rec in enumerate(log.records, 1):
            for name, field in rec.items():
                if name.startswith("APP_"):
                    dtype = field.type.upper() or "M"
                    if name in typed_apps and typed_apps[name] != dtype:
                        raise LogError(f"{log.path} QSO {index}: inconsistent ADI types for {name}; align source exports")
                    typed_apps[name] = dtype
    return [Field(f"USERDEF{i}", field.type, field.value)
            for i, (_, field) in enumerate(by_name.values(), 1)]


def encode(records, custom):
    header = [Field("ADIF_VER", "", "3.1.6"), Field("PROGRAMID", "", "QSO-STITCH"), *custom]
    lines = ["QSO Stitch merged log", "".join(f.tag() for f in header) + "<EOH>"]
    lines.extend("".join(f.tag() for f in record.values()) + "<EOR>" for record in records)
    return ("\n".join(lines) + "\n").encode("ascii")
