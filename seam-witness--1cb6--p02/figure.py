"""Export a comparative figure using only the standard library."""
import base64
import struct
import zlib


def png_uri(pixels, zoom=5):
    def chunk(kind, payload):
        return (struct.pack(">I", len(payload)) + kind + payload +
                struct.pack(">I", zlib.crc32(kind + payload) & 0xffffffff))
    width, height = len(pixels[0]) * zoom, len(pixels) * zoom
    header = struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0)
    scanlines = b"".join((b"\0" + b"".join(bytes([value]) * zoom for value in row)) * zoom
                         for row in pixels)
    data = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) +
            chunk(b"IDAT", zlib.compress(scanlines, 9)) + chunk(b"IEND", b""))
    return "data:image/png;base64," + base64.b64encode(data).decode("ascii")


def montage(examples, summary):
    width, height = 890, 870
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
           f'width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" '
           'aria-labelledby="title desc"><title id="title">When a smooth join erases a line</title>'
           '<desc id="desc">Grayscale fixtures alongside both results. The forward method removes '
           'the annotated line in the final row.</desc><rect width="100%" height="100%" fill="#f6f4ee"/>']
    def label(x, y, words, size=15, fill="#242b2e", weight=400):
        svg.append(f'<text x="{x}" y="{y}" font-family="DejaVu Sans, sans-serif" '
                   f'font-size="{size}" fill="{fill}" font-weight="{weight}">{words}</text>')
    def rule(y):
        svg.append(f'<path d="M32 {y}H858" fill="none" stroke="#c7c5bc"/>')
    label(32, 40, "When a smooth join erases a line", 31, weight=700)
    label(32, 69, "Three geometric textures lose eight columns. A one-column cut tests stroke survival.", 16)
    rule(87)
    label(32, 119, "Fixture", 16, weight=700)
    for x, name in zip((228, 448, 654), ("Source", "Backward energy", "Forward energy")):
        label(x, 119, name, 16, weight=700)
    for i, (family, source, pair) in enumerate(examples):
        y = 137 + 172 * i
        name = "Luminance stroke" if family == "stroke" else family.capitalize()
        label(32, y + 24, name, 17, weight=700)
        label(32, y + 49, "1 seam removed" if family == "stroke" else "8 seams removed")
        label(32, y + 73, "witness" if family == "stroke" else "phase 0", 13, fill="#546266")
        for j, (x, pixels) in enumerate(zip((228, 448, 654), (source, pair[0][0], pair[1][0]))):
            h, w = len(pixels) * 5, len(pixels[0]) * 5
            svg.append(f'<image x="{x}" y="{y}" width="{w}" height="{h}" '
                       f'xlink:href="{png_uri(pixels)}"/>')
            if j:
                metric = pair[j - 1][1]
                text = (f'{metric["feature_kept"]}/{metric["feature_original"]} stroke px retained'
                        if family == "stroke" else f'{metric["contrast_per_pixel"]:.2f} contrast / px')
            else:
                text = f'{len(source[0])} × {len(source)} px'
            label(x, y + 143, text, 13, fill="#3f5158")
        rule(y + 158)
    label(32, 846, f'All 12 textures: forward / backward total novel-edge contrast = '
          f'{summary["pooled_ratio"]:.3f}.', 15, weight=700)
    return "\n".join(svg + ["</svg>"]) + "\n"
