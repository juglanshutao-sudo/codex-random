"""Reader for horizontal, one-bit BDF glyphs."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Glyph:
    name: str
    line: int
    advance: int
    points: tuple


@dataclass
class Font:
    name: str
    ascent: int
    descent: int
    glyphs: dict


def integers(value, count):
    result = tuple(map(int, value.split()))
    if len(result) != count:
        raise ValueError(f"应有 {count} 个整数")
    return result


def read_font(data):
    lines = data.decode("latin-1").splitlines()
    header = {}
    glyphs = {}
    seen = 0
    index = 0
    ended = False
    if not lines or lines[0].strip() not in ("STARTFONT 2.1", "STARTFONT 2.2"):
        raise ValueError("需要 BDF 2.1 或 2.2")
    try:
        while index < len(lines):
            line = lines[index].strip()
            index += 1
            if not line or line.startswith("COMMENT "):
                continue
            parts = line.split(None, 1)
            key, value = parts[0], parts[1] if len(parts) == 2 else ""
            if key == "ENDFONT":
                ended = True
                break
            if key != "STARTCHAR":
                if key in ("BITMAP", "ENDCHAR"):
                    raise ValueError("字形块错位")
                header[key] = value.strip('"')
                continue
            start = index
            name = value
            fields = {}
            while index < len(lines) and lines[index].strip() != "BITMAP":
                parts = lines[index].split(None, 1)
                index += 1
                if not parts or parts[0] == "COMMENT":
                    continue
                if len(parts) != 2 or parts[0] in ("STARTCHAR", "ENDFONT") or parts[0] in fields:
                    raise ValueError("字形属性缺失或重复")
                fields[parts[0]] = parts[1]
            index += 1
            w, h, dx, dy = integers(fields["BBX"], 4)
            adv, vadv = integers(fields.get("DWIDTH", header.get("DWIDTH", "")), 2)
            if min(w, h) < 0 or vadv != 0:
                raise ValueError("需要非负尺寸与水平 DWIDTH")
            encoding = tuple(map(int, fields["ENCODING"].split()))
            if len(encoding) not in (1, 2) or (len(encoding) == 2 and encoding[0] != -1):
                raise ValueError("无效 ENCODING")
            points = []
            row_bytes = (w + 7) // 8
            for r in range(h):
                row = lines[index].strip()
                index += 1
                if len(row) != 2 * row_bytes:
                    raise ValueError("位图行字节数与 BBX 不符")
                for b, byte in enumerate(bytes.fromhex(row)):
                    for bit in range(8):
                        x = b * 8 + bit
                        if x < w and byte & (128 >> bit):
                            points.append((dx + x, -dy - h + r))
            if lines[index].strip() != "ENDCHAR":
                raise ValueError("需要 ENDCHAR")
            index += 1
            seen += 1
            code = encoding[0]
            if code == -1:
                continue  # Secondary numbers on unencoded glyphs are non-standard.
            if not 0 <= code <= 0x10ffff or 0xd800 <= code <= 0xdfff or code in glyphs:
                raise ValueError(f"无效或重复编码 {code}")
            glyphs[code] = Glyph(name, start, adv, tuple(points))
        if not ended or seen != int(header["CHARS"]):
            raise ValueError("ENDFONT 缺失或 CHARS 数量不符")
        if any(s.strip() for s in lines[index:]):
            raise ValueError("ENDFONT 后存在数据")
        if header.get("METRICSSET", "0") == "1" or len(header["SIZE"].split()) != 3:
            raise ValueError("需要带水平度量的单色 BDF")
        registry = header.get("CHARSET_REGISTRY", "").upper()
        encoding = header.get("CHARSET_ENCODING", "")
        if not registry:
            registry, encoding = header["FONT"].upper().split("-")[-2:]
        if (registry, encoding) not in (("ISO10646", "1"), ("ISO8859", "1")):
            raise ValueError(f"无法按 Unicode 解读字符集 {registry}-{encoding}")
        _, height, _, yoff = integers(header["FONTBOUNDINGBOX"], 4)
        ascent = int(header.get("FONT_ASCENT", height + yoff))
        descent = int(header.get("FONT_DESCENT", -yoff))
        if min(ascent, descent) < 0 or ascent + descent == 0:
            raise ValueError("行高无效")
        return Font(header["FONT"], ascent, descent, glyphs)
    except (ValueError, IndexError, KeyError) as exc:
        raise ValueError(f"BDF 第 {min(index, len(lines))} 行附近：{exc}") from exc
