"""Read just the ELF metadata needed for detached GNU debug-file selection."""
from dataclasses import dataclass
import hashlib
import mmap
import os
from pathlib import Path
import struct
import zlib


class InvalidELF(ValueError):
    pass


@dataclass(frozen=True)
class Artifact:
    path: Path
    build_id: str | None
    debuglink: str | None
    expected_crc: int | None
    crc: int
    sha256: str
    has_lines: bool
    abi: tuple


def inspect(path):
    path = Path(path)
    with path.open("rb") as file:
        if os.fstat(file.fileno()).st_size < 16:
            raise InvalidELF("truncated ELF identification")
        with mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ) as data:
            return parse(path, data)


def parse(path, data):
    if data[:4] != b"\x7fELF" or data[4] not in (1, 2) or data[5] not in (1, 2):
        raise InvalidELF("invalid ELF identification")
    bits, encoding = data[4:6]
    order = {1: "<", 2: ">"}[encoding]

    def unpack(layout, offset):
        fmt = struct.Struct(order + layout)
        if offset < 0 or offset + fmt.size > len(data):
            raise InvalidELF("truncated structure")
        return fmt.unpack_from(data, offset)

    header = unpack("HHIIIIIHHHHHH" if bits == 1 else "HHIQQQIHHHHHH", 16)
    typ, machine, version = header[:3]
    table = header[5]
    stride, count, names_index = header[-3:]
    section_layout = "IIIIIIIIII" if bits == 1 else "IIQQQQIIQQ"
    if version != 1 or data[6] != 1 or not table or stride < struct.calcsize(order + section_layout):
        raise InvalidELF("unsupported or missing ELF section table")

    def section(index):
        return unpack(section_layout, table + stride * index)

    first = section(0)
    count = count or first[5]
    if names_index == 0xffff:
        names_index = first[6]
    if not 0 < names_index < count or table + count * stride > len(data):
        raise InvalidELF("invalid section count or string-table index")

    def bounds(offset, size):
        if offset + size > len(data):
            raise InvalidELF("section extends beyond end of file")
        return offset + size

    string_section = section(names_index)
    if string_section[1] != 3:
        raise InvalidELF("section-name table is not STRTAB")
    start, size = string_section[4:6]
    stop = bounds(start, size)
    build_ids = set()
    link = None
    crc = None
    has_lines = False
    for index in range(1, count):
        name_at, kind, _, _, offset, length, *_ = section(index)
        name_end = data.find(b"\0", start + name_at, stop)
        if name_end < 0:
            raise InvalidELF("invalid section name")
        name = data[start + name_at:name_end]
        if kind == 8:  # SHT_NOBITS often has no on-disk data in separate debug files.
            continue
        end = bounds(offset, length)
        if name in (b".debug_line", b".zdebug_line") and length:
            has_lines = True
        if name == b".gnu_debuglink":
            term = data.find(b"\0", offset, end)
            if term <= offset or link is not None:
                raise InvalidELF("empty or duplicated debuglink")
            crc_at = offset + ((term - offset + 4) // 4) * 4
            if crc_at + 4 != end:
                raise InvalidELF("invalid debuglink CRC offset")
            link = os.fsdecode(data[offset:term])
            if link in (".", "..") or "/" in link:
                raise InvalidELF("debuglink must contain a basename")
            crc, = unpack("I", crc_at)
        if kind == 7:  # SHT_NOTE; build-id section name is conventional, not required.
            cursor = offset
            while cursor < end:
                if cursor + 12 > end:
                    if end - cursor < 8 and not any(data[cursor:end]):
                        break
                    raise InvalidELF("truncated ELF note header")
                namesz, descsz, note_type = unpack("III", cursor)
                nstart = cursor + 12
                # ELF GNU build-id notes use 4-byte alignment. GNU property notes
                # can specify 8, but are not build IDs and may occupy another section.
                alignment = 8 if section(index)[8] == 8 else 4
                align = lambda n: (n + alignment - 1) // alignment * alignment
                dstart = offset + align(nstart - offset + namesz)
                dend = dstart + descsz
                if nstart + namesz > end or dend > end:
                    raise InvalidELF("truncated ELF note body")
                if note_type == 3 and namesz == 4 and data[nstart:nstart + 4] == b"GNU\0":
                    if not 2 <= descsz <= 128:
                        raise InvalidELF("invalid or unsupported build ID length")
                    build_ids.add(data[dstart:dend].hex())
                cursor = offset + align(dend - offset)
    if len(build_ids) > 1:
        raise InvalidELF("conflicting build IDs")
    return Artifact(path, next(iter(build_ids), None), link, crc, zlib.crc32(data),
                    hashlib.sha256(data).hexdigest(), has_lines, (bits, encoding, machine, typ))
