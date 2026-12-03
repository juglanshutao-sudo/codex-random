"""V0: cross-reference the real example through the TTX serialization."""
import hashlib
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree as ET

from fontTools.ttLib import TTFont

path = Path(__file__).resolve().parents[1] / 'samples/NotoSans-Regular.ttf'
with TTFont(path) as font:
    output = BytesIO()
    font.saveXML(output, tables=['GDEF', 'GSUB'])
root = ET.fromstring(output.getvalue())
caret_list = root.find('./GDEF/LigCaretList')
names = [entry.get('value') for entry in caret_list.findall('Coverage/Glyph')]
idx = names.index('f_f_i')
values = [int(c.get('value')) for c in caret_list.findall(f'LigGlyph[@index="{idx}"]/CaretValue/Coordinate')]
matches = [(lookup.get('index'), group.get('glyph'), lig.get('components'))
           for lookup in root.findall('./GSUB/LookupList/Lookup')
           for group in lookup.findall('LigatureSubst/LigatureSet')
           for lig in group.findall('Ligature[@glyph="f_f_i"]')]
assert values == [315, 631] and matches == [('38', 'f', 'f,i')] and len(names) == 5
print(f'{path.name} sha256={hashlib.sha256(path.read_bytes()).hexdigest()}')
print(f'GDEF coverage={len(names)} index={idx} glyph=f_f_i coordinates={values}')
print(f'GSUB Lookup[38] f + f + i -> f_f_i | expected boundaries=2')
