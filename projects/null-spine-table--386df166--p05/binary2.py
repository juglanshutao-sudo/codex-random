"""Decode the network-byte-order BINARY2 row layout."""
from dataclasses import dataclass
import math
import re
import struct


class FormatError(ValueError):
    pass


FORMATS = {
    "boolean": "B", "unsignedByte": "B", "char": "B", "unicodeChar": "H",
    "short": "h", "int": "i", "long": "q", "float": "f", "double": "d",
    "floatComplex": "ff", "doubleComplex": "dd", "bit": None,
}
INTEGERS = {"unsignedByte", "short", "int", "long"}
ARRAYSIZE = re.compile(r"(?:[1-9][0-9]*x)*(?:[1-9][0-9]*\*?|\*)")


@dataclass(frozen=True)
class Field:
    name: str
    identifier: str
    datatype: str
    arraysize: str
    dims: tuple
    variable: bool
    maximum: int | None
    stride: int
    item: struct.Struct | None
    magic: int | float | None

    @classmethod
    def parse(cls, element):
        a = element.attrib
        kind = a.get("datatype", "")
        label = a.get("ID") or a.get("name") or "FIELD"
        if kind not in FORMATS:
            raise FormatError(f"{label}: unsupported datatype {kind!r}")
        size = a.get("arraysize", "")
        if size and not ARRAYSIZE.fullmatch(size):
            raise FormatError(f"{label}: invalid arraysize {size!r}")
        parts = size.split("x") if size else []
        variable = size.endswith("*")
        maximum = None
        if variable:
            literal = parts.pop()[:-1]
            maximum = int(literal) if literal else None
        dims = tuple(int(x) for x in parts)
        stride = math.prod(dims)
        item = struct.Struct(">" + FORMATS[kind]) if kind != "bit" else None
        magic = None
        for values in element.findall(element.tag[:-5] + "VALUES"):
            if "ref" in values.attrib:
                raise FormatError(f"{label}: referenced VALUES metadata is unsupported")
            if "null" not in values.attrib:
                continue
            literal = values.attrib["null"]
            try:
                if kind in INTEGERS:
                    if literal.lower().startswith("0x"):
                        magic = int(literal, 16)
                        if kind != "unsignedByte" and magic >= 1 << (item.size * 8 - 1):
                            magic -= 1 << (item.size * 8)
                    else:
                        magic = int(literal)
                    item.pack(magic)
                elif kind in ("float", "double"):
                    magic = item.unpack(item.pack(float(literal)))[0]
                else:
                    raise ValueError
            except (ValueError, OverflowError, struct.error) as exc:
                raise FormatError(f"{label}: unsupported VALUES null={literal!r} for {kind}") from exc
        return cls(a.get("name", ""), a.get("ID", ""), kind, size, dims,
                   variable, maximum, stride, item, magic)

    def count_bytes(self, count):
        return (count + 7) // 8 if self.item is None else self.item.size * count

    def check_count(self, count):
        if count < 0 or count % self.stride or (
            self.maximum is not None and count > self.stride * self.maximum
        ):
            raise FormatError(f"element count {count} violates arraysize={self.arraysize!r}")

    def number(self, x):
        if self.magic is not None and (x == self.magic or
                isinstance(x, float) and math.isnan(x) and math.isnan(self.magic)):
            return None
        if isinstance(x, float) and not math.isfinite(x):
            return "NaN" if math.isnan(x) else ("+Inf" if x > 0 else "-Inf")
        return x

    def string(self, data):
        if self.datatype == "char":
            return data.partition(b"\x00")[0].decode("ascii")
        chars = []
        for (point,) in self.item.iter_unpack(data):
            if point == 0:
                break
            if 0xd800 <= point <= 0xdfff:
                raise FormatError("surrogate code unit in UCS-2 string")
            chars.append(chr(point))
        return "".join(chars)

    def decode(self, raw, count):
        dims = list(self.dims)
        if self.variable:
            dims.append(count // self.stride)
        if self.datatype in ("char", "unicodeChar"):
            if len(dims) < 2:
                return self.string(raw)
            width = dims.pop(0) * self.item.size
            values = [self.string(raw[i:i+width]) for i in range(0, len(raw), width)]
        elif self.datatype == "bit":
            if count % 8 and raw[-1] & ((1 << (8 - count % 8)) - 1):
                raise FormatError("nonzero bit-array padding")
            values = [(raw[i // 8] >> (7 - i % 8)) & 1 for i in range(count)]
        elif self.datatype == "boolean":
            mapping = {**dict.fromkeys(b"Tt1", True), **dict.fromkeys(b"Ff0", False),
                       **dict.fromkeys(b"\x00 ?", None)}
            try:
                values = [mapping[b] for b in raw]
            except KeyError as exc:
                raise FormatError(f"invalid boolean byte 0x{exc.args[0]:02x}") from exc
        elif self.datatype.endswith("Complex"):
            values = [[self.number(r), self.number(i)] for r, i in self.item.iter_unpack(raw)]
        else:
            values = [self.number(x) for (x,) in self.item.iter_unpack(raw)]
        if not dims:
            return values[0]
        for width in dims[:-1]:
            values = [values[i:i+width] for i in range(0, len(values), width)]
        return values


def rows(stream, end, fields, projection, nrows=None):
    """Yield records. Offsets are relative to the decoded STREAM, never the XML."""
    if not fields:
        raise FormatError("BINARY2 table has no FIELD declarations")
    masklen = (len(fields) + 7) // 8
    missing_bits = (-len(fields)) % 8
    row = 0
    wanted = dict(projection)

    def require(size, label):
        offset = stream.tell()
        if size > end - offset:
            raise FormatError(f"row {row}, {label} at byte {offset}: need {size}, have {end-offset}")

    while stream.tell() < end:
        row += 1
        if nrows is not None and row > nrows:
            raise FormatError(f"row {row} at byte {stream.tell()}: exceeds declared nrows={nrows}")
        require(masklen, "null flags")
        flags = stream.read(masklen)
        if missing_bits and flags[-1] & ((1 << missing_bits) - 1):
            raise FormatError(f"row {row}, null flags at byte {stream.tell()-1}: nonzero padding")
        result = {}
        for index, field in enumerate(fields):
            label = f"column {index+1} ({field.identifier or field.name})"
            offset = stream.tell()
            count = field.stride
            if field.variable:
                require(4, label + " count")
                count = int.from_bytes(stream.read(4), "big", signed=True)
                try:
                    field.check_count(count)
                except FormatError as exc:
                    raise FormatError(f"row {row}, {label} at byte {offset}: {exc}") from exc
            size = field.count_bytes(count)
            require(size, label + " payload")
            masked = flags[index // 8] & (128 >> (index % 8))
            if masked or index not in wanted:
                stream.seek(size, 1)
                if index in wanted:
                    result[index] = None
            else:
                start = stream.tell()
                try:
                    result[index] = field.decode(stream.read(size), count)
                except (FormatError, UnicodeError) as exc:
                    raise FormatError(f"row {row}, {label} at byte {start}: {exc}") from exc
        yield {key: result[i] for i, key in projection}
    if nrows is not None and row != nrows:
        raise FormatError(f"end at byte {end}: expected {nrows} rows, decoded {row}")
