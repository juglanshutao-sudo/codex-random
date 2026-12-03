"""Rebuild the original one-axis ligature example from a few straight strokes."""
from pathlib import Path
import sys

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import newTable
from fontTools.ttLib.tables import otTables
from fontTools.varLib.builder import buildVarData, buildVarRegionList, buildVarStore


def strokes(xs):
    pen = TTGlyphPen(None)
    for x in xs:
        pen.moveTo((x, 0))
        pen.lineTo((x, 600))
        pen.lineTo((x + 75, 600))
        pen.lineTo((x + 75, 0))
        pen.closePath()
    return pen.glyph()


def build(target):
    fb = FontBuilder(1000, isTTF=True)
    glyphs = {'.notdef': strokes([]), 'f': strokes([40]), 'i': strokes([40]), 'fi': strokes([40, 420])}
    fb.setupGlyphOrder(list(glyphs))
    fb.setupCharacterMap({102: 'f', 105: 'i'})
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics({n: (700 if n == 'fi' else 350, 40 if n != '.notdef' else 0) for n in glyphs})
    fb.setupHorizontalHeader(ascent=800, descent=-200)
    fb.setupNameTable({'familyName': 'Caret Folio Axis Proof', 'styleName': 'Regular',
                       'psName': 'CaretFolioAxisProof-Regular'})
    fb.setupOS2()
    fb.setupPost()
    fb.setupFvar([('wght', 100, 400, 900, 'Weight')], [])
    font = fb.font
    font['avar'] = newTable('avar')
    font['avar'].segments = {'wght': {-1.: -1., 0.: 0., 0.5: 0.75, 1.: 1.}}
    font['gvar'] = newTable('gvar')
    font['gvar'].variations = {name: [] for name in glyphs}
    addOpenTypeFeaturesFromString(font, '''
        feature liga { sub f i by fi; } liga;
        table GDEF { LigatureCaretByPos fi 300; } GDEF;
    ''')
    gdef = font['GDEF'].table
    gdef.Version = 0x00010003
    regions = buildVarRegionList([{'wght': (0., 1., 1.)}], ['wght'])
    gdef.VarStore = buildVarStore(regions, [buildVarData([0], [[80]])])
    caret = gdef.LigCaretList.LigGlyph[0].CaretValue[0]
    caret.Format = 3
    caret.DeviceTable = otTables.Device()
    caret.DeviceTable.DeltaFormat = 0x8000
    caret.DeviceTable.StartSize = caret.DeviceTable.EndSize = 0
    font['head'].created = font['head'].modified = 3849984000
    font.recalcTimestamp = False
    font.save(target)
    font.close()


if __name__ == '__main__':
    build(sys.argv[1] if len(sys.argv) == 2 else Path(__file__).with_name('AxisProof.ttf'))
