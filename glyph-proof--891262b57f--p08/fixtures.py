"""Build the original 1000-unit proof alphabet, then subset it with fontTools."""
from pathlib import Path
import argparse
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools import subset


def polygon(*contours):
    pen = TTGlyphPen(None)
    for points in contours:
        pen.moveTo(points[0])
        for point in points[1:]:
            pen.lineTo(point)
        pen.closePath()
    return pen.glyph()


def rect(x, y, w, h):
    return [(x,y),(x,y+h),(x+w,y+h),(x+w,y)]


def build(directory):
    directory.mkdir(parents=True, exist_ok=True)
    glyphs = {
        '.notdef': polygon(rect(40,0,380,680), list(reversed(rect(110,70,240,540)))),
        'unused': polygon(rect(70,0,460,580)),
        'space': polygon(),
        'f': polygon([(100,0),(100,410),(30,410),(30,475),(100,475),(100,605),
                      (170,690),(335,690),(335,615),(202,615),(175,572),(175,475),
                      (305,475),(305,410),(175,410),(175,0)]),
        'i': polygon(rect(60,0,80,470),rect(60,580,80,85)),
        'a': polygon([(35,0),(35,380),(115,470),(365,470),(365,0)],
                     list(reversed([(115,75),(115,340),(150,395),(285,395),(285,75)]))),
        'acutecomb': polygon([(0,0),(88,145),(174,145),(61,0)]),
        'beh': polygon([(28,210),(93,210),(93,90),(510,90),(510,220),
                        (578,220),(578,30),(545,18),(60,18),(28,53)],rect(248,-120,70,65)),
        'beh.init': polygon([(0,35),(0,105),(130,105),(130,260),(197,260),(197,35)],
                            rect(93,-94,65,65)),
        'beh.fina': polygon([(28,215),(95,215),(95,98),(491,98),(491,182),(558,182),
                             (558,105),(610,105),(610,35),(80,35),(28,68)],rect(266,-97,65,65)),
    }
    # This design joins f and i with a continuous bar in the upper counter.
    pen = TTGlyphPen(glyphs)
    pen.addComponent('f',(1,0,0,1,0,0))
    pen.addComponent('i',(1,0,0,1,245,0))
    glyphs['fi'] = pen.glyph()
    fb = FontBuilder(1000, isTTF=True)
    fb.setupGlyphOrder(list(glyphs))
    fb.setupCharacterMap({32:'space',102:'f',105:'i',97:'a',0x301:'acutecomb',0x628:'beh'})
    fb.setupGlyf(glyphs)
    widths = {'.notdef':480,'unused':630,'space':275,'f':350,'i':215,'a':415,
              'acutecomb':0,'beh':605,'beh.init':210,'beh.fina':610,'fi':460}
    fb.setupHorizontalMetrics({g:(widths[g],getattr(obj,'xMin',0)) for g,obj in glyphs.items()})
    fb.setupHorizontalHeader(ascent=850,descent=-225)
    fb.setupNameTable(dict(familyName='Glyph Proof Study',styleName='Regular',
                           psName='GlyphProofStudy-Regular', fullName='Glyph Proof Study Regular'))
    fb.setupOS2(sTypoAscender=850,sTypoDescender=-225,usWinAscent=850,usWinDescent=225)
    fb.setupPost()
    fb.setupMaxp()
    addOpenTypeFeaturesFromString(fb.font, """
        languagesystem DFLT dflt; languagesystem latn dflt; languagesystem arab dflt;
        feature liga { script latn; sub f i by fi; } liga;
        markClass acutecomb <anchor 0 0> @TOP;
        feature mark { script latn; pos base a <anchor 178 515> mark @TOP; } mark;
        feature init { script arab; sub beh by beh.init; } init;
        feature fina { script arab; sub beh by beh.fina; } fina;
    """)
    fb.font.recalcTimestamp = False
    fb.font['head'].created = fb.font['head'].modified = 3847392000
    source = directory/'source.ttf'
    fb.save(source)
    for name in ['equivalent', 'lost-liga', 'lost-mark', 'lost-anchor', 'lost-init']:
        with TTFont(source, recalcTimestamp=False) as subfont:
            options = subset.Options()
            options.layout_features = [f for f in ('liga','mark','init','fina')
                                       if f != {'lost-liga':'liga','lost-anchor':'mark','lost-init':'init'}.get(name)]
            options.notdef_outline = True
            cut = subset.Subsetter(options=options)
            text = 'fia ب' + ('' if name == 'lost-mark' else '\u0301')
            cut.populate(text=text)
            cut.subset(subfont)
            subfont.save(directory/(name+'.ttf'))
            if name == 'equivalent':
                subfont.flavor='woff'
                subfont.save(directory/'equivalent.woff')


if __name__ == '__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('directory',type=Path)
    build(ap.parse_args().directory)
