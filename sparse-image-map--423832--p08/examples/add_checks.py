"""Add two format-defined CRC records to the known libsparse demonstration image."""
import struct
import zlib
from pathlib import Path

from generate import BLOCK, logical_image

folder = Path(__file__).resolve().parent
data = bytearray((folder / "release.simg").read_bytes())
if len(data) != 8272 or struct.unpack_from("<I", data, 20)[0] != 4:
    raise ValueError("expected the bundled 4-chunk libsparse fixture")
logical = logical_image()
last_crc = zlib.crc32(logical)
prefix_crc = zlib.crc32(logical[:3 * BLOCK])
struct.pack_into("<II", data, 20, 6, last_crc)
checkpoint = struct.Struct("<HHIII")
data[4152:4152] = checkpoint.pack(0xcac4, 0, 0, 16, prefix_crc)
data += checkpoint.pack(0xcac4, 0, 0, 16, last_crc)
(folder / "checked.simg").write_bytes(data)
