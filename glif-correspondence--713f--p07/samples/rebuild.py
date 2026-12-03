"""Recreate the two small UFO samples from DejaVu Sans 2.37 (Debian package)."""
from pathlib import Path
from types import SimpleNamespace
from fontTools.designspaceLib import DesignSpaceDocument, AxisDescriptor, SourceDescriptor
from fontTools.ttLib import TTFont
from fontTools.ufoLib import UFOWriter

base = Path(__file__).resolve().parent
doc = DesignSpaceDocument()
axis = AxisDescriptor()
axis.name, axis.tag = "Weight", "wght"
axis.minimum, axis.default, axis.maximum = 400, 400, 700
doc.addAxis(axis)
for style, suffix, weight in (("Regular","",400),("Bold","-Bold",700)):
    file = Path("/usr/share/fonts/truetype/dejavu")/f"DejaVuSans{suffix}.ttf"
    with TTFont(file) as font, UFOWriter(base/f"{style}.ufo",formatVersion=3) as writer:
        glyph = font.getGlyphSet()["B"]
        writer.writeInfo(SimpleNamespace(familyName="Correspondence Study",styleName=style,unitsPerEm=2048,
                                         ascender=1901,descender=-483))
        with writer.getGlyphSet() as glyphs:
            glyphs.writeGlyph("B",SimpleNamespace(width=glyph.width,unicodes=[66]),glyph.drawPoints)
            glyphs.writeContents()
        writer.writeLayerContents()
    source = SourceDescriptor()
    source.path = str(base/f"{style}.ufo")
    source.name = style
    source.location = {"Weight":weight}
    doc.addSource(source)
doc.write(base/"Study.designspace")
