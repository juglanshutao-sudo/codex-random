"""Single-frame depth PGM and original sample preservation."""
from array import array
from dataclasses import dataclass
import re
import sys

LIMIT = 6_000_000
MAX_FILE = 48_000_000
WS = b' \t\n\r\v\f'
GAP = re.compile(rb'(?:[ \t\n\r\v\f]+|\#[^\r\n]*)*')
TOKEN = re.compile(rb'[^ \t\n\r\v\f#]+')


@dataclass
class Depth:
    width: int
    height: int
    maximum: int
    samples: bytes | array


def parse_depth(data):
    def token():
        nonlocal pos
        pos = GAP.match(data, pos).end()
        match = TOKEN.match(data, pos)
        if not match:
            raise ValueError("PGM 样本或文件头不完整")
        pos = match.end()
        return match[0]

    def number():
        value = token()
        if not value.isdigit() or len(value) > 10:
            raise ValueError("PGM 期望无符号十进制整数")
        return int(value)

    pos = 0
    fmt = token()
    if fmt not in (b'P2', b'P5'):
        raise ValueError("需要单帧 P2 或 P5 灰度深度图")
    width, height, maximum = number(), number(), number()
    count = width * height
    if not width or not height or count > LIMIT or not 1 <= maximum <= 65535:
        raise ValueError("PGM 尺寸、像素总数或最大灰阶超界")
    if fmt == b'P2':
        samples = array('H', (number() for _ in range(count)))
        if GAP.match(data, pos).end() != len(data):
            raise ValueError("PGM 含多余样本")
    else:
        if pos < len(data) and data[pos] == 35:
            while pos < len(data) and data[pos] not in (10, 13):
                pos += 1
        if pos == len(data) or data[pos] not in WS:
            raise ValueError("P5 缺少栅格分隔符")
        n = count * (1 if maximum < 256 else 2)
        # Accept a CRLF header when the payload length confirms both bytes.
        sep = 2 if data[pos:pos+2] == b'\r\n' and len(data)-pos-2 == n else 1
        raster = data[pos+sep:]
        if len(raster) != n:
            raise ValueError("P5 栅格长度不匹配，仅支持一帧")
        if maximum < 256:
            samples = raster
        else:
            samples = array('H')
            samples.frombytes(raster)
            if sys.byteorder == 'little':
                samples.byteswap()
    if max(samples) > maximum:
        raise ValueError("像素大于 PGM 的最大灰阶")
    return Depth(width, height, maximum, samples)


def read_depth(path):
    if path.stat().st_size > MAX_FILE:
        raise ValueError("文件过大；请使用不超过 600 万像素的 P5")
    data = path.read_bytes()
    try:
        return parse_depth(data), data
    except OverflowError as error:
        raise ValueError("PGM 样本超出 16 位") from error
