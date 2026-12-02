"""Physical format version 1. All integers are unsigned big-endian."""
import hashlib
import os
import struct

PAGE = 4096
HEADER = struct.Struct(">4sQH")
ROOT = struct.Struct(">QQQ")
U16 = struct.Struct(">H")
U64 = struct.Struct(">Q")
FANOUT = 8
KEY_LIMIT = 120
VALUE_LIMIT = 320


class Corrupt(ValueError):
    pass


def page_image(kind, index, payload):
    body = HEADER.pack(kind, index, len(payload)) + payload
    if len(body) > PAGE - 32:
        raise ValueError("payload exceeds one page")
    body = body.ljust(PAGE - 32, b"\0")
    return body + hashlib.sha256(body).digest()


def unpack_page(image, index):
    if len(image) != PAGE or hashlib.sha256(image[:-32]).digest() != image[-32:]:
        raise Corrupt(f"page {index}: length or SHA-256 mismatch")
    kind, stored, size = HEADER.unpack_from(image)
    end = HEADER.size + size
    if stored != index or end > PAGE - 32 or any(image[end:-32]):
        raise Corrupt(f"page {index}: invalid address, size or padding")
    return kind, image[HEADER.size:end]


def write_at(fd, data, offset):
    view = memoryview(data)
    while view:
        written = os.pwrite(fd, view, offset)
        if not written:
            raise OSError("short write without progress")
        offset += written
        view = view[written:]


def root_image(generation, root, count):
    return page_image(b"PVR1", generation % 2, ROOT.pack(generation, root, count))


def read_root(fd, slot):
    image = os.pread(fd, PAGE, slot * PAGE)
    kind, payload = unpack_page(image, slot)
    if kind != b"PVR1" or len(payload) != ROOT.size:
        raise Corrupt("invalid root record")
    gen, root, count = ROOT.unpack(payload)
    if gen % 2 != slot or (root == 0) != (count == 0) or root == 1:
        raise Corrupt("invalid generation, root or count")
    return gen, root, count


def field(value):
    return U16.pack(len(value)) + value


def encode_node(index, leaf, items):
    payload = bytes([len(items)]) + b"".join(
        field(key) + (field(value) if leaf else U64.pack(value))
        for key, value in items
    )
    return page_image(b"PVL1" if leaf else b"PVB1", index, payload)


def decode_node(image, index):
    kind, payload = unpack_page(image, index)
    if kind not in (b"PVL1", b"PVB1") or not payload or not 1 <= payload[0] <= FANOUT:
        raise Corrupt(f"page {index}: invalid node")
    leaf = kind == b"PVL1"
    pos = 1

    def take(size):
        nonlocal pos
        end = pos + size
        if end > len(payload):
            raise Corrupt(f"page {index}: truncated entry")
        data = payload[pos:end]
        pos = end
        return data

    def string(limit):
        size, = U16.unpack(take(2))
        if size > limit:
            raise Corrupt(f"page {index}: oversized field")
        data = take(size)
        try:
            data.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise Corrupt(f"page {index}: invalid UTF-8") from exc
        return data

    items = []
    for _ in range(payload[0]):
        key = string(KEY_LIMIT)
        if not key or (items and items[-1][0] >= key):
            raise Corrupt(f"page {index}: empty or unordered key")
        value = string(VALUE_LIMIT) if leaf else U64.unpack(take(8))[0]
        if not leaf and not 2 <= value < index:
            raise Corrupt(f"page {index}: invalid child address")
        items.append((key, value))
    if pos != len(payload):
        raise Corrupt(f"page {index}: trailing data")
    return leaf, tuple(items)
