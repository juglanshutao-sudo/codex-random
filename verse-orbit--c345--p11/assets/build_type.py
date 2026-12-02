"""Compile a portable outline atlas from one local OpenType font."""
import argparse
import json
import string
from pathlib import Path

HERE = Path(__file__).resolve().parent
LABELS = "回文轨道顺读逆读沿环每三字成句末字留作下句首从起"
DEFAULT_FONT = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc"

def outlines(fontfile, index, chars):
    try:
        from fontTools.pens.svgPathPen import SVGPathPen
        from fontTools.ttLib import TTFont, TTLibError
    except ImportError as exc:
        raise ValueError("扩展字模需要 FontTools。请安装 fonttools 或使用现有字模。") from exc
    try:
        source = TTFont(fontfile, fontNumber=index)
    except TTLibError as exc:
        raise ValueError(f"字体文件或集合序号无效：{exc}") from exc
    with source as font:
        cmap = font.getBestCmap()
        glyphs = font.getGlyphSet()
        units = font["head"].unitsPerEm
        result = {}
        for char in sorted(set(chars)):
            if ord(char) not in cmap:
                raise ValueError(f"字体中没有“{char}”。")
            glyph = glyphs[cmap[ord(char)]]
            pen = SVGPathPen(glyphs)
            glyph.draw(pen)
            result[char] = [units, glyph.width, pen.getCommands()]
    return result

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", default=DEFAULT_FONT)
    parser.add_argument("--index", type=int, default=2)
    parser.add_argument("--vocab", type=Path, default=HERE.parent / "vocabulary.json")
    parser.add_argument("--out", type=Path, default=HERE / "type.json")
    args = parser.parse_args()
    vocab = json.loads(args.vocab.read_text(encoding="utf-8"))
    chars = LABELS + vocab["title"] + "".join(vocab["phrases"]) + string.ascii_uppercase + string.digits + " /.-"
    args.out.write_text(json.dumps(outlines(args.font, args.index, chars), ensure_ascii=False, sort_keys=True), encoding="utf-8")
