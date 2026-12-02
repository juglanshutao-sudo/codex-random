"""Raw Tajima records. Integer units are 0.1 mm, positive Y points up."""

from dataclasses import dataclass
import re


class FormatError(ValueError):
    pass


# For each balanced-ternary digit: byte, positive mask, negative mask, weight.
X_DIGITS = ((0, 1, 2, 1), (1, 1, 2, 3), (0, 4, 8, 9),
            (1, 4, 8, 27), (2, 4, 8, 81))
Y_DIGITS = ((0, 128, 64, 1), (1, 128, 64, 3), (0, 32, 16, 9),
            (1, 32, 16, 27), (2, 32, 16, 81))


def axis(raw, digits):
    result = 0
    for index, positive, negative, weight in digits:
        up, down = bool(raw[index] & positive), bool(raw[index] & negative)
        if up and down:
            raise FormatError("opposing bits in one displacement digit")
        result += (up - down) * weight
    return result


@dataclass(frozen=True, slots=True)
class Record:
    number: int
    offset: int
    raw: str
    command: str
    block: int
    start: tuple[int, int]
    end: tuple[int, int]


def decode(data):
    if len(data) < 512:
        raise FormatError("truncated 512-byte header")
    header = data[:512].split(b'\x1a', 1)[0]
    fields = {}
    for line in re.split(b'[\r\n]+', header):
        if len(line) >= 3 and line[2:3] == b':':
            key = line[:2].decode("ascii", "replace")
            fields.setdefault(key, []).append(line[3:].decode("utf-8", "replace").strip())
    if "LA" not in fields:
        raise FormatError("missing LA design label in header")
    records = []
    x = y = 0
    block = 1
    sequin = False
    for offset in range(512, len(data), 3):
        raw = data[offset:offset+3]
        number = len(records) + 1
        context = f"record {number}, byte {offset}"
        if len(raw) != 3:
            raise FormatError(f"{context}: truncated instruction")
        if raw == b'\0\0\xf3':
            records.append(Record(number, offset, raw.hex(), "end", block, (x, y), (x, y)))
            return fields, records, data[offset+3:]
        if raw[2] & 3 != 3:
            raise FormatError(f"{context}: invalid low control bits")
        try:
            dx, dy = axis(raw, X_DIGITS), axis(raw, Y_DIGITS)
        except FormatError as exc:
            raise FormatError(f"{context}: {exc}") from exc
        command = ("stitch", "sequin_mode", "sequin_eject" if sequin else "jump",
                   "color_change")[raw[2] >> 6]
        destination = x+dx, y+dy
        records.append(Record(number, offset, raw.hex(), command, block, (x, y), destination))
        x, y = destination
        if command == "sequin_mode":
            sequin = not sequin
        if command == "color_change":
            block += 1
    raise FormatError(f"byte {len(data)}: missing canonical END (00 00 F3)")
