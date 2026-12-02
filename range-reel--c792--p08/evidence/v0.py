"""Probe inferred offsets against independent FFmpeg muxer output and ISO boxes."""
import re
import struct
from pathlib import Path

demo = Path(__file__).resolve().parents[1] / "demo"
blob = (demo / "reel.mp4").read_bytes()
explicit = [(int(n), int(o)) for n, o in re.findall(
    r"#EXT-X-BYTERANGE:(\d+)@(\d+)", (demo / "encoder.m3u8").read_text())]
cursor = None
for spec, expected in zip(re.findall(r"#EXT-X-BYTERANGE:(.+)", (demo / "rundown.m3u8").read_text()), explicit, strict=True):
    size, _, offset = spec.partition("@")
    start = int(offset) if offset else cursor
    assert (int(size), start) == expected
    cursor = start + int(size)
    types = []
    at = start
    while at < cursor:
        n, kind = struct.unpack_from(">I4s", blob, at)
        assert n >= 8
        types.append(kind.decode("ascii"))
        at += n
    assert at == cursor and "moof" in types and "mdat" in types
    print(f"[{start},{cursor}) = {' + '.join(types)}")
assert cursor == len(blob)
print("Three fragments agree with encoder offsets and independently parsed box boundaries.")
