"""Hand-addressed specimen, deliberately independent of the production parser."""
import struct
import zlib


def png_block(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


def run():
    png = b"\x89PNG\r\n\x1a\n" + png_block(b"IHDR", struct.pack(">2I5B", 1, 1, 8, 2, 0, 0, 0))
    png += png_block(b"IDAT", zlib.compress(b"\0\x40\xc0\xff")) + png_block(b"IEND", b"")
    idx = b"".join(struct.pack(">4sII", *row) for row in
                   [(b"Exec", 0, 82), (b"Pict", 3, 94), (b"Pict", 9, 94), (b"Pict", 7, 110)])
    payload = b"IFRSRIdx\0\0\0\x34\0\0\0\x04" + idx
    payload += b"ANNO\0\0\0\x01x\0ZCOD\0\0\0\x04test"
    payload += b"Rect\0\0\0\x08\0\0\0\x10\0\0\0\x10"
    payload += b"PNG " + struct.pack(">I", len(png)) + png + bytes(len(png) % 2)
    payload += b"Fspc\0\0\0\x04\0\0\0\x07"
    data = b"FORM" + struct.pack(">I", len(payload)) + payload
    pos, headers = 12, {}
    while pos < len(data):
        kind, n = struct.unpack_from(">4sI", data, pos)
        headers[pos] = kind
        pos += 8 + n + (n % 2)
    assert pos == len(data) and [*headers][:5] == [12, 72, 82, 94, 110]
    for i in range(4):
        kind, number, target = struct.unpack_from(">4sII", data, 24 + i * 12)
        print(f"{kind.decode()} {number}: row {24+i*12} -> header {target} {headers[target]!r}")
    assert data[81] == 0 and data[80:81] == b"x" and data[-4:] == bytes.fromhex("00000007")
    print("ANNO payload 80, pad 81; Fspc -> Pict 7 -> PNG header 110")
    return data


if __name__ == "__main__":
    run()
