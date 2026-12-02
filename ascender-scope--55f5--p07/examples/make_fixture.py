"""Build the original, deterministic, eight-glyph AscenderScope regression font."""
import sys
from pathlib import Path

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphComponent


def rectangle(bottom, top):
    pen = TTGlyphPen(None)
    pen.moveTo((0, bottom))
    pen.lineTo((200, bottom))
    pen.lineTo((200, top))
    pen.lineTo((0, top))
    pen.closePath()
    return pen.glyph()


def component(name, y):
    item = GlyphComponent()
    item.glyphName, item.x, item.y, item.flags = name, 0, y, 0
    return item


def composite(*parts):
    glyph = Glyph()
    glyph.numberOfContours = -1
    glyph.components = list(parts)
    return glyph


def build(path):
    pen = TTGlyphPen(None)
    pen.moveTo((0, 0))
    pen.qCurveTo((100, 1500), (200, 0))
    pen.closePath()
    # Maximum y(t) = 3000 t(1-t) = 750; control-point maximum is 1500.
    arch = pen.glyph()
    attached = component("mark", 0)
    del attached.x, attached.y
    attached.firstPt, attached.secondPt = 2, 0
    glyphs = {
        ".notdef": rectangle(0, 600),
        "space": TTGlyphPen(None).glyph(),
        "arch": arch,
        "mark": rectangle(0, 120),
        "body": rectangle(-320, 700),
        "attached": composite(component("body", 0), attached),
        "stack": composite(component("attached", 160)),
        "deep.alt": rectangle(-390, -250),
    }
    fb = FontBuilder(1000, isTTF=True)
    fb.setupGlyphOrder(list(glyphs))
    fb.setupCharacterMap({32: "space", 65: "arch", 66: "body", 67: "attached",
                          68: "stack", 0xE002: "stack", 0x301: "mark"})
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics({name: (500, 0) for name in glyphs})
    fb.setupHorizontalHeader(ascent=850, descent=-300, lineGap=60)
    fb.setupNameTable({"familyName": "AscenderScope Fixture", "styleName": "Regular"})
    fb.setupOS2(sTypoAscender=800, sTypoDescender=-250, sTypoLineGap=100,
                usWinAscent=900, usWinDescent=350, version=4, fsSelection=192)
    fb.setupPost()
    fb.font["head"].created = fb.font["head"].modified = 3800000000
    fb.font.recalcTimestamp = False
    fb.save(path)


if __name__ == "__main__":
    build(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("adversary.ttf"))
