"""Build deterministic single-face sfnt fixtures with real glyph and cmap tables."""
from pathlib import Path
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable


ROOT = Path(__file__).resolve().parent / "fixtures"


def make_face(folder, face, scalars, mode="normal"):
    cmap = {cp: ("space" if cp == 32 else f"g{cp:X}") for cp in scalars}
    if mode == "zero":
        cmap[0x58] = ".notdef"
    glyphs = [".notdef", *sorted(set(cmap.values()) - {".notdef"})]
    fb = FontBuilder(1000, isTTF=True)
    fb.setupGlyphOrder(glyphs)
    fb.setupCharacterMap(cmap)
    outlines = {}
    for name in glyphs:
        pen = TTGlyphPen(None)
        if name != "space":
            pen.moveTo((60, 0))
            pen.lineTo((260, 650))
            pen.lineTo((460, 0))
            pen.closePath()
        outlines[name] = pen.glyph()
    fb.setupGlyf(outlines)
    fb.setupHorizontalMetrics({g: (520, 0) for g in glyphs})
    fb.setupHorizontalHeader(ascent=800, descent=-200)
    fb.setupNameTable({"familyName": "Typecase Fixture " + face,
                       "styleName": "Regular", "psName": "TypecaseFixture-" + face})
    fb.setupOS2(sTypoAscender=800, sTypoDescender=-200, usWinAscent=800, usWinDescent=200)
    fb.setupPost()
    fb.setupMaxp()
    if mode == "legacy":
        sub = CmapSubtable.newSubtable(0)
        sub.platformID, sub.platEncID, sub.language, sub.cmap = 1, 0, 0, cmap
        fb.font["cmap"].tables = [sub]
    if mode == "conflict":
        # Leave 'A' in the BMP subtable only. The preferred format 12 omits it.
        for sub in fb.font["cmap"].tables:
            if sub.format == 12:
                sub.cmap = {cp: name for cp, name in sub.cmap.items() if cp != 65}
    fb.font["head"].created = fb.font["head"].modified = 3850000000
    fb.font.recalcTimestamp = False
    fb.save(folder / (face + ".ttf"))


def generate(folder=ROOT):
    folder.mkdir(parents=True, exist_ok=True)
    for face, chars in (("A", "abcd"), ("B", "abe"), ("C", "cdf"), ("D", "abe")):
        make_face(folder, face, map(ord, chars))
    make_face(folder, "Edge", [32, 0x65, 0x301, 0x1F642], "zero")
    make_face(folder, "Legacy", [65], "legacy")
    make_face(folder, "Conflict", [65, 66, 0x1F642], "conflict")


if __name__ == "__main__":
    generate()
