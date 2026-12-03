"""Independent DejaVu B round trip: GLIF -> TrueType, varLib -> static instance."""
import argparse
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
import json
import tempfile
import xml.etree.ElementTree as ET

from fontTools.designspaceLib import DesignSpaceDocument
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.pointPen import PointToSegmentPen
from fontTools.pens.recordingPen import RecordingPointPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ufoLib.glifLib import readGlyphFromString
from fontTools.varLib import build
from fontTools.varLib.interpolatable import test as check_interpolation
from fontTools.varLib.instancer import instantiateVariableFont


BASE = Path(__file__).resolve().parent


def read_points(raw):
    recorder = RecordingPointPen()
    readGlyphFromString(raw, glyphObject=SimpleNamespace(), pointPen=recorder, validate=True)
    rings = []
    for command, args, kwargs in recorder.value:
        if command == "beginPath":
            rings.append([])
        elif command == "addPoint":
            rings[-1].append((args[0], args[1]))
    return rings


def canonical(ring):
    # Numeric coordinates plus incoming segment kind distinguish controls.
    tokens = [(xy,kind or "") for xy,kind in ring]
    return min(tuple(tokens[i:]+tokens[:i]) for i in range(len(tokens)))


def master(raw, path, style, weight):
    pen = TTGlyphPen(None)
    metrics = SimpleNamespace()
    readGlyphFromString(raw, glyphObject=metrics, pointPen=PointToSegmentPen(pen), validate=True)
    font = FontBuilder(2048,isTTF=True)
    font.setupGlyphOrder([".notdef","B"])
    font.setupCharacterMap({66:"B"})
    glyph = pen.glyph()
    font.setupGlyf({".notdef":TTGlyphPen(None).glyph(),"B":glyph})
    font.setupHorizontalMetrics({".notdef":(800,0),"B":(metrics.width,min(x for x,y in glyph.coordinates))})
    font.setupHorizontalHeader(ascent=1901,descent=-483)
    font.setupNameTable({"familyName":"Correspondence Study","styleName":style,
                         "psName":"CorrespondenceStudy-"+style,
                         "fullName":"Correspondence Study "+style,"uniqueFontIdentifier":"CorrespondenceStudy-"+style})
    font.setupOS2(sTypoAscender=1901,sTypoDescender=-483,usWinAscent=1901,usWinDescent=483,usWeightClass=weight)
    font.setupPost()
    font.setupMaxp()
    font.save(path)


def verify(bundle):
    a = (BASE/"samples/Regular.ufo/glyphs/B_.glif").read_bytes()
    b = (BASE/"samples/Bold.ufo/glyphs/B_.glif").read_bytes()
    fixed = (bundle/"aligned.glif").read_bytes()
    mid = (bundle/"instance.glif").read_bytes()
    old = read_points(b)
    assert Counter(map(canonical,old)) == Counter(map(canonical,read_points(fixed)))
    left = read_points(a)
    gold = []
    # Known source topology: lower counter, upper counter, outside.
    for i, (j, start) in enumerate(((1,7),(0,7),(2,8))):
        ring = old[j][start:]+old[j][:start]
        assert [p[1] for p in ring] == [p[1] for p in left[i]]
        gold.append([(((x+u)/2,(y+v)/2),k) for ((x,y),k),((u,v),_) in zip(left[i],ring)])
    assert read_points(mid) == gold
    with tempfile.TemporaryDirectory() as td:
        temp = Path(td)
        doc = DesignSpaceDocument.fromfile(BASE/"samples/Study.designspace")
        for src,raw,weight in zip(doc.sources,(a,fixed),(400,700)):
            src.path = str(temp/(src.name+".ttf"))
            master(raw,src.path,src.name,weight)
        master(b,temp/"unaligned.ttf","Original",700)
        with TTFont(doc.sources[0].path) as first, TTFont(doc.sources[1].path) as last, TTFont(temp/"unaligned.ttf") as original:
            before = check_interpolation([first.getGlyphSet(),original.getGlyphSet()],glyphs=["B"],upem=2048)
            after = check_interpolation([first.getGlyphSet(),last.getGlyphSet()],glyphs=["B"],upem=2048)
            baseline = Counter(issue["type"] for issue in before["B"])
            assert baseline["contour_order"] and not after.get("B")
        variable,_,_ = build(doc)
        variable.save(temp/"study.ttf")
        with TTFont(temp/"study.ttf") as reopened:
            assert "gvar" in reopened and "fvar" in reopened
            instance = instantiateVariableFont(reopened,{"wght":550},inplace=False)
            master(mid,temp/"mid.ttf","Middle",550)
            with TTFont(temp/"mid.ttf") as gold_font:
                actual = instance["glyf"]["B"]
                reference = gold_font["glyf"]["B"]
                assert list(actual.endPtsOfContours) == list(reference.endPtsOfContours)
                assert [f & 1 for f in actual.flags] == [f & 1 for f in reference.flags]
                error = max(abs(u-v) for p,q in zip(actual.coordinates,reference.coordinates) for u,v in zip(p,q))
                assert error <= 1
                assert instance["hmtx"]["B"][0] == gold_font["hmtx"]["B"][0]
                return {"glyph":"B","source":"DejaVu Sans 2.37","contours":len(gold),
                        "points":sum(map(len,gold)),"fixed_contours_cyclically_equal":True,
                        "glif_midpoint_error":0,"variable_tables":["fvar","gvar"],"weight":550,
                        "compiled_max_error_font_units":error,
                        "interpolatable_before":dict(baseline),"interpolatable_after":{},
                        "advance":instance["hmtx"]["B"][0]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("bundle",type=Path)
    print(json.dumps(verify(parser.parse_args().bundle),indent=2,ensure_ascii=False))
