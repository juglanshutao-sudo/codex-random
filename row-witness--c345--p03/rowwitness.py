"""Reversible PNG filters for 8-bit single-channel scanlines."""
from itertools import product
import struct
import zlib


def predictor(mode, left, above, corner):
    if mode == 0:
        return 0
    if mode == 1:
        return left
    if mode == 2:
        return above
    if mode == 3:
        return (left + above) // 2
    if mode != 4:
        raise ValueError(f"unknown filter {mode}")
    estimate = left + above - corner
    dl = abs(estimate - left)
    da = abs(estimate - above)
    dc = abs(estimate - corner)
    if dl <= da and dl <= dc:
        return left
    if da <= dc:
        return above
    return corner


def apply_filter(row, prior, mode):
    residual = bytearray()
    left = corner = 0
    for value, above in zip(row, prior, strict=True):
        residual.append((value - predictor(mode, left, above, corner)) & 255)
        left, corner = value, above
    return bytes(residual)


def undo_filter(residual, prior, mode):
    row = bytearray()
    left = corner = 0
    for delta, above in zip(residual, prior, strict=True):
        value = (delta + predictor(mode, left, above, corner)) & 255
        row.append(value)
        left, corner = value, above
    return bytes(row)


PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
NAMES = ("none", "sub", "up", "average", "paeth")
SIGNED_ABS = tuple(min(i, 256-i) for i in range(256))


def chunk(kind, data):
    crc = zlib.crc32(kind + data)
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", crc)


def png_bytes(width, height, compressed):
    header = struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0)
    return PNG_MAGIC + chunk(b"IHDR", header) + chunk(b"IDAT", compressed) + chunk(b"IEND", b"")


class Trial:
    """All encodings of one fixed source share the same unfiltered neighbors."""

    def __init__(self, rows):
        self.height = len(rows)
        if not self.height or not rows[0]:
            raise ValueError("expected nonempty image")
        self.width = len(rows[0])
        self.variants = []
        prior = bytes(self.width)
        for row in rows:
            if len(row) != self.width:
                raise ValueError("inconsistent row widths")
            self.variants.append(tuple(apply_filter(row, prior, i) for i in range(5)))
            prior = row

    def residual_stream(self, modes, zero_tags=False):
        return b"".join(
            bytes([0 if zero_tags else mode]) + variants[mode]
            for mode, variants in zip(modes, self.variants, strict=True)
        )

    def compressed(self, modes, zero_tags=False):
        return zlib.compress(self.residual_stream(modes, zero_tags), level=6)

    def file(self, modes):
        return png_bytes(self.width, self.height, self.compressed(modes))

    def heuristic(self):
        return tuple(
            min(range(5), key=lambda m: sum(SIGNED_ABS[b] for b in variants[m]))
            for variants in self.variants
        )

    def search(self, budget=60):
        if budget < 0:
            raise ValueError("negative budget")
        fixed = [(m,) * self.height for m in range(5)]
        adaptive = self.heuristic()
        sizes = {}
        def size(modes):
            if modes not in sizes:
                sizes[modes] = len(self.compressed(modes))
            return sizes[modes]

        best_fixed = min(fixed, key=size)
        initial = min((best_fixed, adaptive), key=size)
        best = initial
        initial_count = len(sizes)
        trace = []
        for count in (4, 8):
            n = min(count, self.height)
            for i in range(n):
                start, stop = i*self.height//n, (i+1)*self.height//n
                for mode in range(5):
                    candidate = best[:start] + (mode,) * (stop-start) + best[stop:]
                    seen = candidate in sizes
                    if not seen and len(sizes) - initial_count >= budget:
                        return best_fixed, adaptive, initial, best, sizes, trace
                    length = size(candidate)
                    improved = length < size(best)
                    if not seen:
                        trace.append((start, stop, mode, length, improved))
                    if improved:
                        best = candidate
        return best_fixed, adaptive, initial, best, sizes, trace

    def exhaustive(self):
        if self.height > 5:
            raise ValueError("exhaustive certificate limited to 5 rows")
        best_size = None
        winners = 0
        best = None
        for modes in product(range(5), repeat=self.height):
            length = len(self.compressed(modes))
            if best_size is None or length < best_size:
                best_size, best, winners = length, modes, 1
            elif length == best_size:
                winners += 1
        return best, best_size, winners


def reconstruct(filtered, width, height):
    if len(filtered) != (width + 1) * height:
        raise ValueError("incorrect scanline count")
    prior = bytes(width)
    for offset in range(0, len(filtered), width + 1):
        prior = undo_filter(filtered[offset+1:offset+width+1], prior, filtered[offset])
        yield prior
