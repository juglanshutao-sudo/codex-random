"""Reproduce the independent review's failure in saved and reopened SFNT binaries."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otTables
from fontTools.varLib.builder import buildVarData, buildVarRegionList, buildVarStore


ROOT = Path(__file__).resolve().parents[1]


def check(font, file, *, store, outer, inner, status, finding):
    table = font['GDEF'].table
    table.Version = 0x00010003 if store else 0x00010002
    table.VarStore = store
    lig_list = table.LigCaretList
    caret = lig_list.LigGlyph[lig_list.Coverage.glyphs.index('f_f_i')].CaretValue[1]
    caret.Format = 3
    device = otTables.Device()
    device.StartSize, device.EndSize, device.DeltaFormat = outer, inner, 0x8000
    caret.DeviceTable = device
    font.save(file)
    command = [sys.executable, str(ROOT / 'caret_folio.py'), str(file), '--glyph', 'f_f_i']
    output = file.with_suffix('.json')
    subprocess.run([*command, '--format', 'json', '-o', str(output)], check=True)
    row = json.loads(output.read_text())['rows'][0]
    adjustment = row['carets'][1]['adjustment']
    assert adjustment == {'kind': 'variation-index', 'outer': outer, 'inner': inner, 'status': status}, adjustment
    assert row['findings'] == ([finding] if finding else []), row
    filtered = subprocess.check_output([*command, '--findings-only'], text=True)
    assert ('f_f_i  gid' in filtered) == bool(finding), filtered
    print(f'GDEF {table.Version:#x}, {outer}/{inner}: {status}; findings={row["findings"]}')


with TemporaryDirectory() as tmp, TTFont(ROOT / 'samples/NotoSans-Regular.ttf') as font:
    path = Path(tmp) / 'case.ttf'
    region_list = buildVarRegionList([{'wght': (0., 1., 1.)}], ['wght'])
    store = buildVarStore(region_list, [buildVarData([0], [[80]])])
    for fixture_store, outer, inner, status, finding in [
        (None, 4, 17, 'missing-store', 'invalid-variation-reference'),
        (None, 65535, 65535, 'no-variation', None),
        (store, 1, 0, 'outer-out-of-range', 'invalid-variation-reference'),
        (store, 0, 1, 'inner-out-of-range', 'invalid-variation-reference'),
        (store, 65535, 0, 'outer-out-of-range', 'invalid-variation-reference'),
        (store, 0, 65535, 'inner-out-of-range', 'invalid-variation-reference'),
        (store, 0, 0, 'valid', None),
        (store, 65535, 65535, 'no-variation', None),
    ]:
        check(font, path, store=fixture_store, outer=outer, inner=inner, status=status, finding=finding)
