"""Optional maintainer tool to regenerate the small OFL musical glyph outlines."""
from pathlib import Path
import json
import sys
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen


class Outline(BasePen):
    def __init__(self, glyphs):
        super().__init__(glyphs)
        self.commands = []

    def point(self, op, *points):
        self.commands.append([op, *[round(v, 3) for p in points for v in p]])

    def _moveTo(self, pt): self.point('m', pt)
    def _lineTo(self, pt): self.point('l', pt)
    def _curveToOne(self, a, b, c): self.point('c', a, b, c)
    def _closePath(self): self.point('z')


font = TTFont(sys.argv[1])
glyphs = font.getGlyphSet()
outlines = {}
for label, code in dict(g=0x1d11e, f=0x1d122, sharp=0x266f, flat=0x266d).items():
    pen = Outline(glyphs)
    glyphs[font.getBestCmap()[code]].draw(pen)
    outlines[label] = pen.commands
Path(__file__).with_name('glyphs.json').write_text(json.dumps(outlines, separators=(',', ':')) + '\n')
