"""Exercise the public CLI on two original fonts and temporary binary derivatives."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from fontTools.ttLib import TTFont, TTCollection
from fontTools.ttLib.tables import otTables as ot

ROOT = Path(__file__).resolve().parents[1]
latin = ROOT / 'samples/NotoSans-Regular.ttf'
arabic = ROOT / 'samples/NotoSansArabic-Regular.ttf'


def run(path, *args, code=0):
    result = subprocess.run([sys.executable, str(ROOT / 'caret_folio.py'), str(path), *map(str, args)],
                            capture_output=True, text=True)
    assert result.returncode == code, (result.stdout, result.stderr, result.returncode)
    return result


def report(path, *args):
    return json.loads(run(path, '--format', 'json', *args).stdout)


with TemporaryDirectory() as tmp:
    temp = Path(tmp)
    outfile = temp / 'report.json'
    run(latin, '--format', 'json', '-o', outfile)
    data = json.loads(outfile.read_text())
    assert data['summary']['GDEF_coverage'] == 5
    assert data['summary']['type4_outputs'] == 203 and len(data['rows']) == 5
    ffi = next(r for r in data['rows'] if r['glyph'] == 'f_f_i')
    assert ffi['findings'] == [] and [v['design_coordinate'] for v in ffi['carets']] == [315, 631]
    assert ffi['sources'][0]['components'] == ['f', 'f', 'i']
    assert len(report(latin, '--scope', 'all')['rows']) == 203
    print('Latin: 5 declared ligatures, 203 type-4 outputs; F1 ffi and saved JSON checked.')

    rows = report(arabic, '--findings-only')['rows']
    by_name = {r['glyph']: r for r in rows}
    assert by_name['uniFDF2']['direct_boundary_counts'] == [3, 4]
    assert by_name['uniFDF2']['findings'] == ['multiple-sources', 'ambiguous-count']
    assert by_name['uniFDFD']['findings'] == ['unknown-source']
    assert by_name['uniFDF3']['findings'] == ['missing-carets']
    print('Arabic: ambiguous uniFDF2, missing uniFDF3, unknown source uniFDFD checked.')

    font = TTFont(latin)
    ligs = font['GDEF'].table.LigCaretList
    points = ligs.LigGlyph[ligs.Coverage.glyphs.index('f_f_i')].CaretValue
    points[0].Format = 2
    points[0].CaretValuePoint = 1
    points[1].Format = 3
    device = ot.Device()
    device.StartSize, device.EndSize, device.DeltaFormat, device.DeltaValue = 12, 13, 1, [1, -1]
    points[1].DeviceTable = device
    lookup = font['GSUB'].table.LookupList.Lookup[38]
    wrapper = ot.ExtensionSubst()
    wrapper.Format, wrapper.ExtensionLookupType, wrapper.ExtSubTable = 1, 4, lookup.SubTable[0]
    lookup.LookupType, lookup.SubTable = 7, [wrapper]
    derived = temp / 'format-test.ttf'
    font.save(derived)
    row = report(derived, '--glyph', 'f_f_i')['rows'][0]
    a, b = row['carets']
    assert a['outline_xy'] == list(font['glyf']['f_f_i'].getCoordinates(font['glyf'])[0][1])
    assert b['adjustment'] == {'kind': 'device', 'ppem_start': 12, 'ppem_end': 13, 'pixel_deltas': [1, -1]}
    assert row['sources'][0]['extension'] and 'design_coordinate' not in a
    device.StartSize, device.EndSize, device.DeltaFormat = 2, 3, 0x8000
    points[0].CaretValuePoint = 65535
    font.save(derived)
    row = report(derived, '--glyph', 'f_f_i')['rows'][0]
    assert row['carets'][1]['adjustment'] == {'kind': 'variation-index', 'outer': 2, 'inner': 3, 'status': 'missing-store'}
    assert 'invalid-point' in row['findings']
    del font['GDEF']
    font.save(derived)
    assert report(derived, '--glyph', 'fi')['rows'][0]['findings'] == ['missing-carets']
    del font['GSUB']
    font.save(derived)
    assert report(derived)['rows'] == []
    font.close()
    print('Derived TTF: F2 point, invalid point, F3 device and variation reference, ext7→4, absent tables checked.')

    ttc = TTCollection()
    ttc.fonts = [TTFont(latin), TTFont(arabic)]
    collection = temp / 'faces.ttc'
    ttc.save(collection)
    ttc.close()
    assert report(collection, '--face', 1, '--glyph', 'uniFDF2')['summary']['GDEF_coverage'] == 551
    run(collection, '--face', 2, code=2)
    run(latin, '--face', 1, code=2)
    run(latin, '--glyph', 'not-a-glyph', code=2)
    assert 'overwrite' in run(latin, '-o', latin, code=2).stderr
    before = outfile.read_bytes()
    run(outfile, '-o', outfile, code=2)
    assert outfile.read_bytes() == before
    print('Collection member 1, invalid member/glyph/font, input overwrite and saved report preservation checked.')
