"""Cross-decode original generated RGB and RGBA rasters with pinned upstream C."""
import hashlib
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from qoi_codec import Header, encode, decode
from opbook import read_pam


def fixtures():
    yield "workshop", *read_pam((ROOT / "examples/workshop.pam").read_bytes(), 0)
    yield "initial-run-index", Header(3,1,4,0), bytes.fromhex("000000ff e00000ff 000000ff")
    for depth in (3, 4):
        rng = random.Random(903 + depth)
        palette = [bytes((r, 11, b, 77 if depth == 4 else 255))[:depth]
                   for b in (4, 5) for r in (21, 85, 149, 213)]
        raw = bytearray()
        for i in range(384):
            length = (1, 2, 61, 62, 63, 124, 125)[i%7]
            raw += rng.choice(palette) * length
        yield f"collision-run-{depth}", Header(len(raw)//depth, 1, depth, 1), raw


def main():
    with TemporaryDirectory() as tmp:
        base = Path(tmp)
        bridge = base / "bridge"
        subprocess.run(["cc", "-std=c99", "-O2", str(ROOT / "tests/reference/bridge.c"),
                        "-o", str(bridge)], check=True)
        for name, header, raw in fixtures():
            encoded = encode(header, raw)
            source, output, recode = (base / name for name in ("ours.qoi", "external.raw", "external.qoi"))
            source.write_bytes(encoded)
            subprocess.run([str(bridge), str(source), str(output), str(recode)], check=True)
            if output.read_bytes() != raw:
                raise ValueError(f"C reference decode mismatch: {name}")
            external = recode.read_bytes()
            other_header, rgba = decode(external)
            if header.channels == 3:
                expected = bytearray(len(raw)//3*4)
                for c in range(3):
                    expected[c::4] = raw[c::3]
                expected[3::4] = bytes([255])*header.pixels
            else:
                expected = raw
            if other_header != header or rgba != expected:
                raise ValueError(f"Opbook decode mismatch: {name}")
            print(f"{name}: {header.pixels} pixels, ours {len(encoded)} B, C {len(external)} B, "
                  f"both decoded rasters exact; raw sha256 {hashlib.sha256(raw).hexdigest()}")


if __name__ == "__main__":
    main()
