"""Bounded binary framing and checksum-first decoding of NMEA GSV sentences."""
from dataclasses import dataclass
import re

MAX_RECORD = 1024
CLOCK = re.compile(rb"(\d{1,12})(?:\.(\d{1,9}))?")
TAG = re.compile(rb"\$([A-Z]{2})([A-Z]{3})(?:,|\*)")


class WireError(ValueError):
    def __init__(self, code, detail):
        super().__init__(detail)
        self.code = code


@dataclass(frozen=True)
class Page:
    talker: str
    signal: str | None
    total: int
    number: int
    visible: int
    rows: tuple
    wire: str


def records(stream):
    """Yield one bounded physical record or None per oversized line."""
    while chunk := stream.readline(MAX_RECORD + 1):
        if len(chunk) > MAX_RECORD:
            while chunk and not chunk.endswith(b"\n"):
                chunk = stream.readline(MAX_RECORD + 1)
            yield None
        else:
            yield chunk.removesuffix(b"\n").removesuffix(b"\r")


def unwrap(record):
    if record.startswith(b"$"):
        return None, record
    stamp, tab, sentence = record.partition(b"\t")
    match = CLOCK.fullmatch(stamp) if tab else None
    if not match:
        raise WireError("framing", "expected $sentence or seconds<TAB>$sentence")
    seconds, fraction = match.groups()
    nanos = int(seconds) * 10**9 + int((fraction or b"").ljust(9, b"0"))
    return nanos, sentence


def number(value, lower, upper, label):
    if not re.fullmatch(r"-?[0-9]+" if lower < 0 else r"[0-9]+", value):
        raise WireError("field", f"invalid {label}: {value!r}")
    result = int(value)
    if not lower <= result <= upper:
        raise WireError("field", f"{label} outside {lower}..{upper}: {value!r}")
    return result


def parse(sentence):
    tag = TAG.match(sentence)
    if not tag:
        raise WireError("framing", "missing NMEA address")
    if tag[2] != b"GSV":
        return None
    body, star, checksum = sentence[1:].partition(b"*")
    if not star or not re.fullmatch(rb"[0-9A-Fa-f]{2}", checksum):
        raise WireError("checksum_format", "expected * followed by two hex digits")
    calculated = 0
    for byte in body:
        calculated ^= byte
    if int(checksum, 16) != calculated:
        raise WireError("checksum_mismatch", f"wire={checksum.decode()} computed={calculated:02X}")
    try:
        fields = body.decode("ascii").split(",")
    except UnicodeDecodeError:
        raise WireError("encoding", "GSV payload must be ASCII") from None
    if len(fields) < 4:
        raise WireError("header", "expected total, page, satellites-in-view")
    total = number(fields[1], 1, 9, "total pages")
    part = number(fields[2], 1, total, "page number")
    visible = number(fields[3], 0, 99, "satellites in view")
    data = fields[4:]
    signal = None
    if len(data) % 4 == 1:
        signal = data.pop().upper()
        if not re.fullmatch("[0-9A-F]?", signal):
            raise WireError("signal", "expected one hex digit or an empty signal field")
    if len(data) % 4 or len(data) > 16:
        raise WireError("field_count", "expected up to four satellite quadruples and optional signal")
    rows = []
    for at in range(0, len(data), 4):
        ident, elev, azim, snr = data[at:at + 4]
        if not any((ident, elev, azim, snr)):
            continue
        rows.append({
            "sv": number(ident, 1, 999, "SV ID"),
            "elevation_deg": number(elev, -90, 90, "elevation") if elev else None,
            "azimuth_deg": number(azim, 0, 359, "azimuth") if azim else None,
            "snr_db": number(snr, 0, 99, "SNR") if snr else None,
        })
    return Page(fields[0][:2], signal, total, part, visible, tuple(rows), sentence.decode("ascii"))
