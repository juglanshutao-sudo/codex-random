"""Render the four delivered key images of an original orbital calibration shot."""
from pathlib import Path
import math
import struct
import zlib


def chunk(tag, payload):
    return (struct.pack('>I', len(payload)) + tag + payload +
            struct.pack('>I', zlib.crc32(tag + payload)))


def render(frame):
    width, height = 224, 128
    angle = (frame - 1001) * 0.26 - 1.82
    rows = bytearray()
    for y in range(height):
        rows.append(0)
        for x in range(width):
            dx, dy = x - 112, y - 65
            radius = math.hypot(dx, dy)
            glow = max(0, 1 - radius/130)
            color = [12+int(9*glow), 25+int(14*glow), 36+int(14*glow)]
            if x % 16 == 0 or y % 16 == 0:
                color = [28, 50, 60]
            if abs(radius-44) < 0.8 or abs(radius-48) < 0.5:
                color = [74, 132, 137]
            if abs(dx) < 1 and abs(dy) < 6 or abs(dy) < 1 and abs(dx) < 6:
                color = [166, 190, 177]
            beam = dx * math.cos(angle) + dy * math.sin(angle)
            offset = abs(-dx * math.sin(angle) + dy * math.cos(angle))
            if 0 < beam < 44 and offset < 1.25:
                color = [191, 166, 101]
            dot = math.hypot(dx-44*math.cos(angle), dy-44*math.sin(angle))
            if dot < 4.7:
                color = [245, 214, 136]
            if 8 <= y < 11 and 9 <= x < 9 + 9*(frame-1000):
                color = [134, 182, 168]
            rows.extend(color)
    header = struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', header) +
            chunk(b'IDAT', zlib.compress(rows, 9)) + chunk(b'IEND', b''))


if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser(description='生成一个新的原创 PNG 导出目录')
    p.add_argument('directory', type=Path)
    p.add_argument('frames', type=int, nargs='+', choices=range(1001,1009))
    args = p.parse_args()
    args.directory.mkdir()
    for n in sorted(set(args.frames)):
        (args.directory / ('sh014_v03.beauty.%04d.png' % n)).write_bytes(render(n))
